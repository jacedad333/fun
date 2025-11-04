"""
Image handler for Flickr integration and image management.
"""
import os
import logging
import requests
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import flickrapi
from document_parser import ImagePlaceholder


@dataclass
class FlickrImage:
    """Represents a Flickr image."""
    id: str
    title: str
    url_original: str
    url_large: str
    url_medium: str
    description: str
    owner: str


class ImageHandler:
    """Handler for image operations including Flickr integration."""

    def __init__(self, client_config: Dict):
        """
        Initialize image handler.

        Args:
            client_config: Client configuration dictionary
        """
        self.logger = logging.getLogger(__name__)
        self.client_config = client_config
        self.flickr_enabled = client_config.get('flickr_enabled', False)
        self.flickr_api = None

        if self.flickr_enabled:
            self._init_flickr()

    def _init_flickr(self):
        """Initialize Flickr API client."""
        api_key = self.client_config.get('flickr_api_key')
        api_secret = self.client_config.get('flickr_api_secret')

        if not api_key or not api_secret:
            self.logger.warning("Flickr enabled but API credentials missing")
            self.flickr_enabled = False
            return

        try:
            self.flickr_api = flickrapi.FlickrAPI(
                api_key,
                api_secret,
                format='parsed-json'
            )
            self.logger.info("Flickr API initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Flickr API: {e}")
            self.flickr_enabled = False

    def search_flickr_images(
        self,
        search_text: str,
        max_results: int = 5
    ) -> List[FlickrImage]:
        """
        Search for images on Flickr.

        Args:
            search_text: Search query
            max_results: Maximum number of results

        Returns:
            List of FlickrImage objects
        """
        if not self.flickr_enabled or not self.flickr_api:
            return []

        try:
            user_id = self.client_config.get('flickr_user_id')

            # Search parameters
            search_params = {
                'text': search_text,
                'per_page': max_results,
                'sort': 'relevance',
                'extras': 'description,url_o,url_l,url_m,owner_name'
            }

            # If user_id is specified, search only that user's photos
            if user_id:
                search_params['user_id'] = user_id

            # Perform search
            results = self.flickr_api.photos.search(**search_params)

            images = []
            for photo in results.get('photos', {}).get('photo', []):
                image = FlickrImage(
                    id=photo['id'],
                    title=photo.get('title', ''),
                    url_original=photo.get('url_o', ''),
                    url_large=photo.get('url_l', ''),
                    url_medium=photo.get('url_m', ''),
                    description=photo.get('description', {}).get('_content', ''),
                    owner=photo.get('ownername', '')
                )
                images.append(image)

            self.logger.info(f"Found {len(images)} Flickr images for '{search_text}'")
            return images

        except Exception as e:
            self.logger.error(f"Error searching Flickr: {e}")
            return []

    def download_image(self, url: str, save_path: str) -> bool:
        """
        Download an image from URL.

        Args:
            url: Image URL
            save_path: Path to save image

        Returns:
            True if successful
        """
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(save_path), exist_ok=True)

            # Download image
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()

            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            self.logger.info(f"Downloaded image to {save_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error downloading image from {url}: {e}")
            return False

    def process_image_placeholders(
        self,
        content: str,
        placeholders: List[ImagePlaceholder]
    ) -> Tuple[str, List[str]]:
        """
        Process image placeholders in content.

        If Flickr is enabled: Search for images and replace placeholders
        If Flickr is disabled: Remove or keep placeholders based on config

        Args:
            content: Blog content with placeholders
            placeholders: List of ImagePlaceholder objects

        Returns:
            Tuple of (processed_content, list_of_downloaded_image_paths)
        """
        processed_content = content
        downloaded_images = []

        if self.flickr_enabled:
            # Process each placeholder with Flickr
            for placeholder in sorted(placeholders, key=lambda p: p.position, reverse=True):
                result = self._process_placeholder_with_flickr(placeholder)

                if result:
                    image_html, image_path = result
                    # Replace placeholder with image HTML
                    processed_content = processed_content.replace(
                        placeholder.full_match,
                        image_html
                    )
                    if image_path:
                        downloaded_images.append(image_path)
                else:
                    # If Flickr search failed, handle based on config
                    if self.client_config.get('image_placeholder_behavior') == 'remove':
                        processed_content = processed_content.replace(
                            placeholder.full_match,
                            ''
                        )

        else:
            # Flickr not enabled
            if self.client_config.get('image_placeholder_behavior') == 'remove':
                # Remove all placeholders
                for placeholder in placeholders:
                    processed_content = processed_content.replace(
                        placeholder.full_match,
                        ''
                    )
            # Otherwise keep placeholders as-is

        return processed_content, downloaded_images

    def _process_placeholder_with_flickr(
        self,
        placeholder: ImagePlaceholder
    ) -> Optional[Tuple[str, str]]:
        """
        Process a single placeholder with Flickr.

        Args:
            placeholder: ImagePlaceholder object

        Returns:
            Tuple of (image_html, local_image_path) or None if failed
        """
        # Search Flickr
        images = self.search_flickr_images(placeholder.description, max_results=1)

        if not images:
            self.logger.warning(
                f"No Flickr images found for: {placeholder.description}"
            )
            return None

        image = images[0]

        # Choose best available URL
        image_url = image.url_large or image.url_medium or image.url_original

        if not image_url:
            self.logger.warning(f"No valid URL for Flickr image {image.id}")
            return None

        # Download image
        image_filename = f"image_{placeholder.number}_{image.id}.jpg"
        image_path = os.path.join('images', image_filename)

        if self.download_image(image_url, image_path):
            # Create HTML for image
            alt_text = placeholder.description
            image_html = (
                f'<img src="{image_path}" '
                f'alt="{alt_text}" '
                f'title="{image.title or alt_text}" />'
            )
            return image_html, image_path
        else:
            return None

    def get_image_stats(self, placeholders: List[ImagePlaceholder]) -> Dict:
        """
        Get statistics about image placeholders.

        Args:
            placeholders: List of ImagePlaceholder objects

        Returns:
            Dictionary with image statistics
        """
        return {
            'total_placeholders': len(placeholders),
            'flickr_enabled': self.flickr_enabled,
            'placeholder_behavior': self.client_config.get('image_placeholder_behavior', 'keep')
        }
