#!/usr/bin/env python3
"""
Blog Poster Automation
Automates posting automotive SEO blogs from Google Docs to WordPress.
"""
import sys
import argparse
import time
from typing import List, Dict, Optional
from colorama import init, Fore, Style

from config import Config
from logger import setup_logger
from google_drive_handler import GoogleDriveHandler
from document_parser import DocumentParser
from image_handler import ImageHandler
from wordpress_handler import WordPressHandler

# Initialize colorama for cross-platform colored output
init(autoreset=True)


class BlogPoster:
    """Main blog poster automation class."""

    def __init__(self, config: Config, dry_run: bool = False):
        """
        Initialize blog poster.

        Args:
            config: Configuration object
            dry_run: If True, preview only without posting
        """
        self.config = config
        self.dry_run = dry_run
        self.logger = setup_logger(
            config.get_log_file(),
            config.get_log_level()
        )

        # Initialize handlers
        self.drive_handler = None
        self.parser = DocumentParser()

        self.logger.info("=" * 60)
        self.logger.info("Blog Poster Automation Started")
        self.logger.info("=" * 60)

    def initialize_drive_handler(self):
        """Initialize Google Drive handler with authentication."""
        if not self.drive_handler:
            credentials_file = self.config.get_google_credentials_file()
            self.drive_handler = GoogleDriveHandler(credentials_file)

    def process_client(self, client_name: str) -> int:
        """
        Process blogs for a specific client.

        Args:
            client_name: Name of the client

        Returns:
            Number of blogs processed
        """
        client_config = self.config.get_client(client_name)

        if not client_config:
            self.logger.error(f"Client not found: {client_name}")
            return 0

        self.logger.info(f"\n{'=' * 60}")
        self.logger.info(f"Processing client: {client_config['name']}")
        self.logger.info(f"WordPress site: {client_config['wordpress_site']}")
        self.logger.info(f"{'=' * 60}\n")

        # Initialize Drive handler if needed
        self.initialize_drive_handler()

        # Get documents from client's folder
        folder_id = client_config['google_drive_folder_id']
        documents = self.drive_handler.list_documents_in_folder(folder_id)

        if not documents:
            self.logger.info("No documents found in 'Ready to Publish' folder")
            return 0

        self.logger.info(f"Found {len(documents)} document(s) to process\n")

        processed_count = 0

        for doc in documents:
            try:
                if self.process_document(doc, client_config):
                    processed_count += 1
            except Exception as e:
                self.logger.error(f"Error processing document {doc['name']}: {e}", exc_info=True)
                continue

        return processed_count

    def process_document(self, doc: Dict, client_config: Dict) -> bool:
        """
        Process a single document.

        Args:
            doc: Document metadata from Google Drive
            client_config: Client configuration

        Returns:
            True if successfully processed
        """
        doc_id = doc['id']
        doc_name = doc['name']

        self.logger.info(f"\n{Fore.CYAN}{'─' * 60}")
        self.logger.info(f"{Fore.CYAN}Processing: {doc_name}")
        self.logger.info(f"{Fore.CYAN}{'─' * 60}{Style.RESET_ALL}\n")

        # Get document content
        content = self.drive_handler.get_document_content(doc_id)

        # Parse document
        blog_content = self.parser.parse_document(content)

        # Initialize handlers
        image_handler = ImageHandler(client_config)
        wp_handler = WordPressHandler(client_config)

        # Process images
        processed_content, downloaded_images = image_handler.process_image_placeholders(
            blog_content.content,
            blog_content.image_placeholders
        )
        blog_content.content = processed_content

        # Show preview
        self.show_preview(blog_content, client_config, downloaded_images)

        # Ask for approval
        if not self.dry_run:
            if not self.get_user_approval():
                self.logger.info("Skipped by user\n")
                return False

            # Post to WordPress
            return self.post_to_wordpress(
                blog_content,
                downloaded_images,
                wp_handler,
                client_config
            )
        else:
            self.logger.info(f"{Fore.YELLOW}Dry run mode - skipping post{Style.RESET_ALL}\n")
            return False

    def show_preview(
        self,
        blog_content,
        client_config: Dict,
        downloaded_images: List[str]
    ):
        """
        Display blog preview in terminal.

        Args:
            blog_content: BlogContent object
            client_config: Client configuration
            downloaded_images: List of downloaded image paths
        """
        print(f"\n{Fore.GREEN}{'═' * 60}")
        print(f"{Fore.GREEN}BLOG PREVIEW")
        print(f"{Fore.GREEN}{'═' * 60}{Style.RESET_ALL}\n")

        print(f"{Fore.CYAN}Client:{Style.RESET_ALL} {client_config['name']}")
        print(f"{Fore.CYAN}WordPress Site:{Style.RESET_ALL} {client_config['wordpress_site']}\n")

        print(f"{Fore.YELLOW}{'─' * 60}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Title:{Style.RESET_ALL} {blog_content.title}")
        print(f"{Fore.YELLOW}{'─' * 60}{Style.RESET_ALL}\n")

        # SEO Metadata
        if blog_content.title_tag:
            print(f"{Fore.MAGENTA}Title Tag:{Style.RESET_ALL} {blog_content.title_tag}")
        if blog_content.meta_description:
            print(f"{Fore.MAGENTA}Meta Description:{Style.RESET_ALL} {blog_content.meta_description}")
        if blog_content.slug:
            print(f"{Fore.MAGENTA}Slug:{Style.RESET_ALL} {blog_content.slug}")
        if blog_content.focus_keywords:
            print(f"{Fore.MAGENTA}Focus Keywords:{Style.RESET_ALL} {blog_content.focus_keywords}")
        if blog_content.seo_keywords:
            print(f"{Fore.MAGENTA}SEO Keywords:{Style.RESET_ALL} {', '.join(blog_content.seo_keywords)}")

        print(f"\n{Fore.CYAN}Word Count:{Style.RESET_ALL} {blog_content.word_count}")

        # Image stats
        total_placeholders = len(blog_content.image_placeholders)
        images_inserted = len(downloaded_images)
        placeholders_remaining = total_placeholders - images_inserted

        print(f"{Fore.CYAN}Total Image Placeholders:{Style.RESET_ALL} {total_placeholders}")
        if downloaded_images:
            print(f"{Fore.GREEN}Images Inserted:{Style.RESET_ALL} {images_inserted}")
        if placeholders_remaining > 0:
            print(f"{Fore.YELLOW}Placeholders Remaining:{Style.RESET_ALL} {placeholders_remaining}")

        print(f"\n{Fore.GREEN}{'═' * 60}{Style.RESET_ALL}\n")

    def get_user_approval(self) -> bool:
        """
        Get user approval to post.

        Returns:
            True if approved
        """
        while True:
            response = input(
                f"{Fore.YELLOW}Post as draft to WordPress? (y/n): {Style.RESET_ALL}"
            ).strip().lower()

            if response in ['y', 'yes']:
                return True
            elif response in ['n', 'no']:
                return False
            else:
                print("Please enter 'y' or 'n'")

    def post_to_wordpress(
        self,
        blog_content,
        downloaded_images: List[str],
        wp_handler: WordPressHandler,
        client_config: Dict
    ) -> bool:
        """
        Post blog to WordPress.

        Args:
            blog_content: BlogContent object
            downloaded_images: List of downloaded image paths
            wp_handler: WordPressHandler instance
            client_config: Client configuration

        Returns:
            True if successful
        """
        self.logger.info(f"{Fore.CYAN}Posting to WordPress...{Style.RESET_ALL}")

        try:
            # Test connection
            if not wp_handler.test_connection():
                self.logger.error("WordPress connection failed")
                return False

            # Upload images
            uploaded_media_ids = []
            for image_path in downloaded_images:
                media_id = wp_handler.upload_image(image_path)
                if media_id:
                    uploaded_media_ids.append(media_id)

            # Create post
            post_result = wp_handler.create_post(
                blog_content,
                uploaded_images=uploaded_media_ids
            )

            if post_result:
                post_url = post_result['link']
                post_id = post_result['id']

                print(f"\n{Fore.GREEN}{'═' * 60}")
                print(f"{Fore.GREEN}✓ SUCCESS!")
                print(f"{Fore.GREEN}{'═' * 60}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}Post ID:{Style.RESET_ALL} {post_id}")
                print(f"{Fore.CYAN}Post URL:{Style.RESET_ALL} {post_url}")
                print(f"{Fore.GREEN}{'═' * 60}{Style.RESET_ALL}\n")

                self.logger.info(f"Successfully posted: {post_url}")
                return True
            else:
                self.logger.error("Failed to create WordPress post")
                return False

        except Exception as e:
            self.logger.error(f"Error posting to WordPress: {e}", exc_info=True)
            return False

    def run(self, client_name: Optional[str] = None, watch: bool = False):
        """
        Run the blog poster.

        Args:
            client_name: Specific client to process (None for all)
            watch: If True, run in watch mode (continuous monitoring)
        """
        try:
            if watch:
                self.logger.info("Starting watch mode (Press Ctrl+C to stop)...")
                self.run_watch_mode(client_name)
            else:
                self.run_once(client_name)

        except KeyboardInterrupt:
            self.logger.info("\nStopped by user")
            sys.exit(0)
        except Exception as e:
            self.logger.error(f"Fatal error: {e}", exc_info=True)
            sys.exit(1)

    def run_once(self, client_name: Optional[str] = None):
        """Run once and process all pending blogs."""
        if client_name:
            # Process specific client
            self.process_client(client_name)
        else:
            # Process all clients
            clients = self.config.get_clients()
            total_processed = 0

            for client in clients:
                count = self.process_client(client['name'])
                total_processed += count

            self.logger.info(f"\n{'=' * 60}")
            self.logger.info(f"Total blogs processed: {total_processed}")
            self.logger.info(f"{'=' * 60}\n")

    def run_watch_mode(self, client_name: Optional[str] = None):
        """Run in watch mode with continuous monitoring."""
        check_interval = 300  # 5 minutes

        while True:
            self.logger.info("Checking for new blogs...")
            self.run_once(client_name)
            self.logger.info(f"Waiting {check_interval} seconds before next check...")
            time.sleep(check_interval)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Blog Poster Automation - Post blogs from Google Docs to WordPress',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run once and process all clients
  python blog_poster.py

  # Process specific client only
  python blog_poster.py --client "RSW Auto"

  # Dry run (preview only, don't post)
  python blog_poster.py --dry-run

  # Watch mode (continuous monitoring)
  python blog_poster.py --watch

  # Use custom config file
  python blog_poster.py --config my_config.json
        """
    )

    parser.add_argument(
        '--client',
        type=str,
        help='Process specific client only'
    )

    parser.add_argument(
        '--watch',
        action='store_true',
        help='Run in watch mode (continuous monitoring)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview only, do not post to WordPress'
    )

    parser.add_argument(
        '--config',
        type=str,
        default='config.json',
        help='Path to configuration file (default: config.json)'
    )

    args = parser.parse_args()

    # Load configuration
    try:
        config = Config(args.config)
    except FileNotFoundError as e:
        print(f"{Fore.RED}Error: {e}{Style.RESET_ALL}")
        sys.exit(1)

    # Create and run blog poster
    poster = BlogPoster(config, dry_run=args.dry_run)
    poster.run(client_name=args.client, watch=args.watch)


if __name__ == '__main__':
    main()
