"""
WordPress REST API handler for posting blogs.
"""
import os
import logging
import requests
from typing import Dict, List, Optional
from base64 import b64encode
from document_parser import BlogContent


class WordPressHandler:
    """Handler for WordPress REST API operations."""

    def __init__(self, client_config: Dict):
        """
        Initialize WordPress handler.

        Args:
            client_config: Client configuration dictionary
        """
        self.logger = logging.getLogger(__name__)
        self.client_config = client_config
        self.site_url = client_config['wordpress_site'].rstrip('/')
        self.username = client_config['wordpress_username']
        self.app_password = client_config['wordpress_app_password']

        # Create auth header
        credentials = f"{self.username}:{self.app_password}"
        self.auth_header = {
            'Authorization': f'Basic {b64encode(credentials.encode()).decode()}'
        }

    def test_connection(self) -> bool:
        """
        Test WordPress API connection.

        Returns:
            True if connection successful
        """
        try:
            url = f"{self.site_url}/wp-json/wp/v2/posts"
            response = requests.get(
                url,
                headers=self.auth_header,
                params={'per_page': 1},
                timeout=10
            )
            response.raise_for_status()
            self.logger.info(f"Successfully connected to WordPress: {self.site_url}")
            return True

        except Exception as e:
            self.logger.error(f"WordPress connection failed: {e}")
            return False

    def upload_image(self, image_path: str, alt_text: str = "") -> Optional[int]:
        """
        Upload an image to WordPress media library.

        Args:
            image_path: Path to local image file
            alt_text: Alt text for the image

        Returns:
            Media ID if successful, None otherwise
        """
        try:
            url = f"{self.site_url}/wp-json/wp/v2/media"

            # Read image file
            with open(image_path, 'rb') as f:
                image_data = f.read()

            # Get filename and mime type
            filename = os.path.basename(image_path)
            mime_type = self._get_mime_type(filename)

            headers = {
                **self.auth_header,
                'Content-Type': mime_type,
                'Content-Disposition': f'attachment; filename="{filename}"'
            }

            response = requests.post(
                url,
                headers=headers,
                data=image_data,
                timeout=30
            )
            response.raise_for_status()

            media_data = response.json()
            media_id = media_data['id']

            # Set alt text if provided
            if alt_text:
                self._update_image_alt_text(media_id, alt_text)

            self.logger.info(f"Uploaded image: {filename} (ID: {media_id})")
            return media_id

        except Exception as e:
            self.logger.error(f"Error uploading image {image_path}: {e}")
            return None

    def _update_image_alt_text(self, media_id: int, alt_text: str):
        """Update alt text for a media item."""
        try:
            url = f"{self.site_url}/wp-json/wp/v2/media/{media_id}"
            data = {'alt_text': alt_text}

            response = requests.post(
                url,
                headers=self.auth_header,
                json=data,
                timeout=10
            )
            response.raise_for_status()

        except Exception as e:
            self.logger.error(f"Error updating alt text for media {media_id}: {e}")

    def _get_mime_type(self, filename: str) -> str:
        """Get MIME type from filename."""
        ext = filename.lower().split('.')[-1]
        mime_types = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'webp': 'image/webp'
        }
        return mime_types.get(ext, 'image/jpeg')

    def create_post(
        self,
        blog_content: BlogContent,
        uploaded_images: List[int] = None,
        categories: List[int] = None,
        tags: List[str] = None
    ) -> Optional[Dict]:
        """
        Create a new WordPress post as draft.

        Args:
            blog_content: BlogContent object with post data
            uploaded_images: List of uploaded media IDs
            categories: List of category IDs
            tags: List of tag names

        Returns:
            Post data dictionary if successful, None otherwise
        """
        try:
            url = f"{self.site_url}/wp-json/wp/v2/posts"

            # Prepare post data
            post_data = {
                'title': blog_content.title_tag or blog_content.title,
                'content': self._format_content_for_wordpress(blog_content.content),
                'status': 'draft',
                'excerpt': blog_content.meta_description or '',
            }

            # Add slug if provided
            if blog_content.slug:
                post_data['slug'] = blog_content.slug

            # Add featured image (first uploaded image)
            if uploaded_images and len(uploaded_images) > 0:
                post_data['featured_media'] = uploaded_images[0]

            # Add categories
            if categories:
                post_data['categories'] = categories

            # Add tags (convert to tag names)
            if tags:
                post_data['tags'] = tags
            elif blog_content.seo_keywords:
                # Use SEO keywords as tags
                post_data['tags'] = blog_content.seo_keywords

            # Create post
            response = requests.post(
                url,
                headers=self.auth_header,
                json=post_data,
                timeout=30
            )
            response.raise_for_status()

            post_result = response.json()
            post_id = post_result['id']
            post_url = post_result['link']

            self.logger.info(f"Created WordPress post (ID: {post_id}): {post_url}")

            # Add SEO metadata if available
            self._add_seo_metadata(post_id, blog_content)

            return post_result

        except Exception as e:
            self.logger.error(f"Error creating WordPress post: {e}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response: {e.response.text}")
            return None

    def _format_content_for_wordpress(self, content: str) -> str:
        """
        Format content for WordPress.

        Args:
            content: Raw content

        Returns:
            Formatted HTML content
        """
        # Convert markdown-style headers to HTML
        lines = content.split('\n')
        formatted_lines = []

        for line in lines:
            # Convert markdown headers
            if line.startswith('# '):
                line = f'<h1>{line[2:].strip()}</h1>'
            elif line.startswith('## '):
                line = f'<h2>{line[3:].strip()}</h2>'
            elif line.startswith('### '):
                line = f'<h3>{line[4:].strip()}</h3>'
            elif line.startswith('#### '):
                line = f'<h4>{line[5:].strip()}</h4>'

            # Wrap paragraphs
            if line.strip() and not line.startswith('<'):
                line = f'<p>{line}</p>'

            formatted_lines.append(line)

        return '\n'.join(formatted_lines)

    def _add_seo_metadata(self, post_id: int, blog_content: BlogContent):
        """
        Add SEO metadata to post (Yoast/RankMath compatible).

        Args:
            post_id: WordPress post ID
            blog_content: BlogContent object
        """
        try:
            # Try to update via post meta endpoint
            url = f"{self.site_url}/wp-json/wp/v2/posts/{post_id}"

            meta_data = {}

            # Yoast SEO meta fields
            if blog_content.focus_keywords:
                meta_data['_yoast_wpseo_focuskw'] = blog_content.focus_keywords

            if blog_content.meta_description:
                meta_data['_yoast_wpseo_metadesc'] = blog_content.meta_description

            if blog_content.title_tag:
                meta_data['_yoast_wpseo_title'] = blog_content.title_tag

            # RankMath meta fields (alternative)
            if blog_content.focus_keywords:
                meta_data['rank_math_focus_keyword'] = blog_content.focus_keywords

            if blog_content.meta_description:
                meta_data['rank_math_description'] = blog_content.meta_description

            if meta_data:
                response = requests.post(
                    url,
                    headers=self.auth_header,
                    json={'meta': meta_data},
                    timeout=10
                )
                # Don't fail if meta update fails (plugin might not be installed)
                if response.status_code == 200:
                    self.logger.info(f"Added SEO metadata to post {post_id}")
                else:
                    self.logger.warning(
                        f"Could not add SEO metadata (plugin may not be installed): "
                        f"{response.status_code}"
                    )

        except Exception as e:
            self.logger.warning(f"Error adding SEO metadata: {e}")
            # Don't fail the whole process if SEO meta update fails

    def get_categories(self) -> List[Dict]:
        """
        Get all categories from WordPress.

        Returns:
            List of category dictionaries
        """
        try:
            url = f"{self.site_url}/wp-json/wp/v2/categories"
            response = requests.get(
                url,
                headers=self.auth_header,
                params={'per_page': 100},
                timeout=10
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            self.logger.error(f"Error fetching categories: {e}")
            return []

    def get_tags(self) -> List[Dict]:
        """
        Get all tags from WordPress.

        Returns:
            List of tag dictionaries
        """
        try:
            url = f"{self.site_url}/wp-json/wp/v2/tags"
            response = requests.get(
                url,
                headers=self.auth_header,
                params={'per_page': 100},
                timeout=10
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            self.logger.error(f"Error fetching tags: {e}")
            return []
