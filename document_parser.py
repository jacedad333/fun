"""
Document parser for extracting blog content and SEO metadata.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class ImagePlaceholder:
    """Represents an image placeholder in the blog."""
    full_match: str
    number: int
    description: str
    position: int


@dataclass
class BlogContent:
    """Parsed blog content with metadata."""
    title: str
    content: str
    focus_keywords: Optional[str] = None
    title_tag: Optional[str] = None
    meta_description: Optional[str] = None
    slug: Optional[str] = None
    seo_keywords: List[str] = None
    image_placeholders: List[ImagePlaceholder] = None
    word_count: int = 0

    def __post_init__(self):
        if self.seo_keywords is None:
            self.seo_keywords = []
        if self.image_placeholders is None:
            self.image_placeholders = []


class DocumentParser:
    """Parser for blog documents."""

    # Regex patterns
    IMAGE_PATTERN = r'\*\*\[IMAGE\s+(\d+):\s*([^\]]+)\]\*\*'
    CLIENT_STORY_PATTERN = r'\*\*\[CLIENT STORY PLACEHOLDER[^\]]*\]\*\*'

    # SEO metadata patterns
    SEO_SECTION_START = r'(?i)^---+\s*SEO\s+METADATA\s*---+|^SEO\s+METADATA:?|^---+\s*$'
    FOCUS_KEYWORDS_PATTERN = r'(?i)^Focus\s+Keywords?:\s*(.+)$'
    TITLE_TAG_PATTERN = r'(?i)^Title\s+Tag:\s*(.+)$'
    META_DESC_PATTERN = r'(?i)^Meta\s+Description:\s*(.+)$'
    SLUG_PATTERN = r'(?i)^Slug:\s*(.+)$'
    SEO_KEYWORDS_PATTERN = r'(?i)^SEO\s+Keywords?:\s*(.+)$'

    def __init__(self):
        """Initialize document parser."""
        self.logger = logging.getLogger(__name__)

    def parse_document(self, content: str) -> BlogContent:
        """
        Parse a blog document and extract content and metadata.

        Args:
            content: Raw document text

        Returns:
            BlogContent object with parsed data
        """
        # Split content and SEO metadata
        main_content, seo_metadata = self._split_content_and_metadata(content)

        # Extract title (first line or H1)
        title = self._extract_title(main_content)

        # Remove client story placeholders
        main_content = self._remove_client_stories(main_content)

        # Find image placeholders
        image_placeholders = self._extract_image_placeholders(main_content)

        # Parse SEO metadata
        seo_data = self._parse_seo_metadata(seo_metadata)

        # Calculate word count (excluding placeholders)
        word_count = self._count_words(main_content)

        blog_content = BlogContent(
            title=title or seo_data.get('title_tag', 'Untitled Blog'),
            content=main_content,
            focus_keywords=seo_data.get('focus_keywords'),
            title_tag=seo_data.get('title_tag'),
            meta_description=seo_data.get('meta_description'),
            slug=seo_data.get('slug'),
            seo_keywords=seo_data.get('seo_keywords', []),
            image_placeholders=image_placeholders,
            word_count=word_count
        )

        self.logger.info(
            f"Parsed document: '{blog_content.title}' "
            f"({word_count} words, {len(image_placeholders)} images)"
        )

        return blog_content

    def _split_content_and_metadata(self, content: str) -> Tuple[str, str]:
        """
        Split document into main content and SEO metadata section.

        Args:
            content: Raw document text

        Returns:
            Tuple of (main_content, seo_metadata)
        """
        lines = content.split('\n')
        seo_start_index = None

        # Look for SEO metadata section
        for i, line in enumerate(lines):
            if re.match(self.SEO_SECTION_START, line.strip()):
                seo_start_index = i
                break

        if seo_start_index is not None:
            main_content = '\n'.join(lines[:seo_start_index]).strip()
            seo_metadata = '\n'.join(lines[seo_start_index:]).strip()
        else:
            main_content = content.strip()
            seo_metadata = ""

        return main_content, seo_metadata

    def _extract_title(self, content: str) -> Optional[str]:
        """
        Extract blog title from content.

        Args:
            content: Main content text

        Returns:
            Title string or None
        """
        lines = content.split('\n')

        for line in lines:
            line = line.strip()
            if line:
                # Check if it's a markdown H1
                if line.startswith('# '):
                    return line[2:].strip()
                # Otherwise use first non-empty line
                return line

        return None

    def _remove_client_stories(self, content: str) -> str:
        """
        Remove client story placeholders from content.

        Args:
            content: Content text

        Returns:
            Content with placeholders removed
        """
        return re.sub(self.CLIENT_STORY_PATTERN, '', content)

    def _extract_image_placeholders(self, content: str) -> List[ImagePlaceholder]:
        """
        Extract all image placeholders from content.

        Args:
            content: Content text

        Returns:
            List of ImagePlaceholder objects
        """
        placeholders = []

        for match in re.finditer(self.IMAGE_PATTERN, content):
            placeholder = ImagePlaceholder(
                full_match=match.group(0),
                number=int(match.group(1)),
                description=match.group(2).strip(),
                position=match.start()
            )
            placeholders.append(placeholder)

        return placeholders

    def _parse_seo_metadata(self, metadata_text: str) -> Dict:
        """
        Parse SEO metadata section.

        Args:
            metadata_text: SEO metadata section text

        Returns:
            Dictionary of SEO metadata
        """
        seo_data = {}
        lines = metadata_text.split('\n')

        for line in lines:
            line = line.strip()

            # Focus Keywords
            match = re.match(self.FOCUS_KEYWORDS_PATTERN, line)
            if match:
                seo_data['focus_keywords'] = match.group(1).strip()
                continue

            # Title Tag
            match = re.match(self.TITLE_TAG_PATTERN, line)
            if match:
                seo_data['title_tag'] = match.group(1).strip()
                continue

            # Meta Description
            match = re.match(self.META_DESC_PATTERN, line)
            if match:
                seo_data['meta_description'] = match.group(1).strip()
                continue

            # Slug
            match = re.match(self.SLUG_PATTERN, line)
            if match:
                seo_data['slug'] = match.group(1).strip()
                continue

            # SEO Keywords
            match = re.match(self.SEO_KEYWORDS_PATTERN, line)
            if match:
                keywords_str = match.group(1).strip()
                # Split by comma and clean
                seo_data['seo_keywords'] = [
                    kw.strip() for kw in keywords_str.split(',')
                    if kw.strip()
                ]
                continue

        return seo_data

    def _count_words(self, content: str) -> int:
        """
        Count words in content (excluding placeholders).

        Args:
            content: Content text

        Returns:
            Word count
        """
        # Remove image placeholders
        clean_content = re.sub(self.IMAGE_PATTERN, '', content)
        # Remove client story placeholders
        clean_content = re.sub(self.CLIENT_STORY_PATTERN, '', clean_content)
        # Remove markdown headers
        clean_content = re.sub(r'^#+\s+', '', clean_content, flags=re.MULTILINE)
        # Count words
        words = clean_content.split()
        return len(words)

    def remove_image_placeholders(self, content: str) -> str:
        """
        Remove all image placeholders from content.

        Args:
            content: Content with placeholders

        Returns:
            Content without placeholders
        """
        return re.sub(self.IMAGE_PATTERN, '', content)
