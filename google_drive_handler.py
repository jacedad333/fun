"""
Google Drive API handler for blog poster automation.
"""
import os
import pickle
import logging
from typing import List, Dict, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']


class GoogleDriveHandler:
    """Handler for Google Drive API operations."""

    def __init__(self, credentials_file: str = "credentials.json"):
        """
        Initialize Google Drive handler.

        Args:
            credentials_file: Path to Google OAuth credentials JSON file
        """
        self.logger = logging.getLogger(__name__)
        self.credentials_file = credentials_file
        self.token_file = "token.json"
        self.service = None
        self._authenticate()

    def _authenticate(self):
        """Authenticate with Google Drive API."""
        creds = None

        # The file token.json stores the user's access and refresh tokens
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)

        # If there are no (valid) credentials available, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                self.logger.info("Refreshing Google Drive credentials...")
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"Google credentials file not found: {self.credentials_file}\n"
                        f"Please follow setup instructions in README.md"
                    )
                self.logger.info("Starting Google Drive authentication flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save the credentials for the next run
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)

        self.service = build('drive', 'v3', credentials=creds)
        self.logger.info("Successfully authenticated with Google Drive API")

    def list_documents_in_folder(self, folder_id: str) -> List[Dict]:
        """
        List all Google Docs in a specific folder.

        Args:
            folder_id: Google Drive folder ID

        Returns:
            List of document metadata dictionaries
        """
        try:
            query = (
                f"'{folder_id}' in parents "
                f"and mimeType='application/vnd.google-apps.document' "
                f"and trashed=false"
            )

            results = self.service.files().list(
                q=query,
                pageSize=100,
                fields="files(id, name, modifiedTime, createdTime)"
            ).execute()

            files = results.get('files', [])
            self.logger.info(f"Found {len(files)} documents in folder {folder_id}")
            return files

        except HttpError as e:
            self.logger.error(f"Error listing documents: {e}")
            raise

    def get_document_content(self, document_id: str) -> str:
        """
        Get the text content of a Google Doc.

        Args:
            document_id: Google Doc ID

        Returns:
            Document text content
        """
        try:
            # Export as plain text
            content = self.service.files().export(
                fileId=document_id,
                mimeType='text/plain'
            ).execute()

            text_content = content.decode('utf-8')
            self.logger.debug(f"Retrieved document {document_id} ({len(text_content)} chars)")
            return text_content

        except HttpError as e:
            self.logger.error(f"Error retrieving document {document_id}: {e}")
            raise

    def get_document_metadata(self, document_id: str) -> Dict:
        """
        Get metadata for a Google Doc.

        Args:
            document_id: Google Doc ID

        Returns:
            Document metadata dictionary
        """
        try:
            metadata = self.service.files().get(
                fileId=document_id,
                fields="id, name, modifiedTime, createdTime, owners"
            ).execute()

            return metadata

        except HttpError as e:
            self.logger.error(f"Error retrieving document metadata: {e}")
            raise

    def move_document(self, document_id: str, new_folder_id: str) -> bool:
        """
        Move a document to a different folder.

        Args:
            document_id: Google Doc ID
            new_folder_id: Target folder ID

        Returns:
            True if successful
        """
        try:
            # Get current parents
            file = self.service.files().get(
                fileId=document_id,
                fields='parents'
            ).execute()
            previous_parents = ",".join(file.get('parents', []))

            # Move the file to the new folder
            self.service.files().update(
                fileId=document_id,
                addParents=new_folder_id,
                removeParents=previous_parents,
                fields='id, parents'
            ).execute()

            self.logger.info(f"Moved document {document_id} to folder {new_folder_id}")
            return True

        except HttpError as e:
            self.logger.error(f"Error moving document: {e}")
            return False
