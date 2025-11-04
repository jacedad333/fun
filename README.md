# Blog Poster Automation

Automate the process of publishing automotive SEO blogs from Google Docs to WordPress sites, with automatic image handling from Flickr when available.

## Features

- **Google Drive Integration**: Monitor specific folders for new blog documents
- **Automatic Parsing**: Extract blog content and SEO metadata from Google Docs
- **Flickr Integration**: Automatically search and insert relevant images (optional per client)
- **WordPress Publishing**: Post blogs as drafts with full SEO metadata
- **Multi-Client Support**: Manage multiple clients with different configurations
- **Preview & Approval**: Review blog preview before posting
- **Comprehensive Logging**: Track all operations with detailed logs

## Time Savings

**Manual Process**: ~15-20 minutes per blog
- Find and insert 7-9 images: 7-10 min
- Copy to WordPress: 2 min
- Format content: 3-5 min
- Add SEO metadata: 2-3 min

**With Automation**: ~1-2 minutes per blog
- Review preview: 1 min
- Approve: 10 seconds

**Monthly Savings**: 20 blogs × 15 min = **5+ hours per month**

## Prerequisites

- Python 3.8 or higher
- Google account with Drive API access
- WordPress site(s) with REST API enabled
- Flickr API account (optional, for automatic image insertion)

## Installation

### 1. Clone the Repository

```bash
cd /path/to/your/directory
git clone <repository-url>
cd blog-poster-automation
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Set Up Google Drive API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Drive API
4. Create OAuth 2.0 credentials:
   - Go to "Credentials" → "Create Credentials" → "OAuth client ID"
   - Choose "Desktop app" as application type
   - Download the credentials JSON file
5. Save the file as `credentials.json` in the project root

### 4. Set Up WordPress Application Passwords

For each WordPress site:

1. Log into WordPress admin
2. Go to Users → Profile
3. Scroll to "Application Passwords"
4. Create a new application password
5. Save the generated password (format: `xxxx xxxx xxxx xxxx`)

### 5. Set Up Flickr API (Optional)

If you want automatic image insertion:

1. Go to [Flickr App Garden](https://www.flickr.com/services/apps/create/)
2. Apply for a non-commercial API key
3. Save your API Key and Secret

### 6. Configure the Application

#### Create config.json

```bash
cp config.json.example config.json
```

Edit `config.json` and configure your clients:

```json
{
  "clients": [
    {
      "name": "RSW Auto",
      "wordpress_site": "https://rswauto.com",
      "wordpress_username": "admin",
      "wordpress_app_password": "xxxx xxxx xxxx xxxx",
      "google_drive_folder_id": "YOUR_FOLDER_ID",
      "flickr_enabled": true,
      "flickr_api_key": "YOUR_API_KEY",
      "flickr_api_secret": "YOUR_API_SECRET",
      "flickr_user_id": "YOUR_USER_ID",
      "image_placeholder_behavior": "remove"
    }
  ]
}
```

**How to get Google Drive Folder ID:**
1. Open the folder in Google Drive
2. Look at the URL: `https://drive.google.com/drive/folders/FOLDER_ID_HERE`
3. Copy the ID from the URL

**image_placeholder_behavior options:**
- `"remove"`: Remove placeholders if Flickr is disabled or image not found
- `"keep"`: Keep placeholders for manual insertion in WordPress

#### Create .env file (optional)

```bash
cp .env.example .env
```

Edit `.env` if needed:

```bash
GOOGLE_CREDENTIALS_FILE=credentials.json
LOG_LEVEL=INFO
LOG_FILE=blog_poster.log
```

## Usage

### First Run - Authentication

On first run, you'll need to authenticate with Google:

```bash
python blog_poster.py --dry-run
```

This will:
1. Open a browser window for Google authentication
2. Ask you to grant Drive access
3. Save authentication token for future use

### Basic Commands

#### Process all clients once

```bash
python blog_poster.py
```

#### Process specific client only

```bash
python blog_poster.py --client "RSW Auto"
```

#### Preview without posting (dry run)

```bash
python blog_poster.py --dry-run
```

#### Watch mode (continuous monitoring every 5 minutes)

```bash
python blog_poster.py --watch
```

#### Use custom config file

```bash
python blog_poster.py --config my_config.json
```

## Blog Format in Google Docs

Your blog document should follow this format:

```
# Blog Title Here

Introduction paragraph...

## Section Heading

Content here...

**[IMAGE 1: mechanic working on car engine]**

More content...

**[IMAGE 2: car dashboard lights]**

**[CLIENT STORY PLACEHOLDER: This will be removed automatically]**

More content...

---
SEO METADATA
---

Focus Keywords: auto repair, car maintenance
Title Tag: Complete Guide to Auto Repair | RSW Auto
Meta Description: Learn everything about auto repair and car maintenance from certified mechanics at RSW Auto.
Slug: complete-guide-auto-repair
SEO Keywords: auto repair, car maintenance, vehicle service, car care
```

### Important Notes:

- **Image placeholders**: Format as `**[IMAGE X: description]**` where X is a number
- **Client stories**: Format as `**[CLIENT STORY PLACEHOLDER: ...]**` - will be automatically removed
- **SEO metadata**: Must be at the end, separated by `---`
- **Headers**: Use markdown format (`#`, `##`, `###`)

## Workflow

1. **Write blog** in Claude or your preferred editor
2. **Save to Google Drive** in the client's folder
3. **Move to "Ready to Publish"** subfolder
4. **Run the script**:
   ```bash
   python blog_poster.py --client "RSW Auto"
   ```
5. **Review preview** in terminal showing:
   - Client name and WordPress site
   - Blog title and SEO metadata
   - Word count
   - Image stats
6. **Approve** by typing `y`
7. Script will:
   - Search Flickr for images (if enabled)
   - Download and insert images
   - Upload images to WordPress
   - Create draft post with SEO metadata
   - Display post URL
8. **Log into WordPress** to review and publish

## Troubleshooting

### Google Drive Authentication Issues

```bash
# Delete token and re-authenticate
rm token.json
python blog_poster.py --dry-run
```

### WordPress Connection Failed

- Verify WordPress REST API is enabled (wp-json endpoint accessible)
- Check application password is correct (no extra spaces)
- Ensure WordPress site URL is correct (https, no trailing slash)
- Test connection: `curl https://yoursite.com/wp-json/wp/v2/posts`

### Flickr Images Not Found

- Verify Flickr API credentials are correct
- Check `flickr_user_id` is set correctly
- Try more specific image descriptions
- Check Flickr API rate limits

### SEO Metadata Not Applied

- Install Yoast SEO or RankMath plugin in WordPress
- Verify the plugin is active
- Check WordPress user has permission to edit post meta

### Images Not Uploading

- Check image file exists in `images/` folder
- Verify WordPress user has upload permissions
- Check WordPress upload size limits
- Review log file for detailed error messages

## File Structure

```
blog-poster-automation/
├── blog_poster.py              # Main CLI script
├── config.py                   # Configuration loader
├── logger.py                   # Logging setup
├── google_drive_handler.py     # Google Drive API
├── document_parser.py          # Blog content parser
├── image_handler.py            # Flickr integration
├── wordpress_handler.py        # WordPress API
├── requirements.txt            # Python dependencies
├── config.json.example         # Configuration template
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
├── README.md                   # This file
├── config.json                 # Your configuration (git-ignored)
├── credentials.json            # Google credentials (git-ignored)
├── token.json                  # Google auth token (git-ignored)
├── .env                        # Environment variables (git-ignored)
├── blog_poster.log             # Log file (git-ignored)
└── images/                     # Downloaded images (git-ignored)
```

## Logging

All operations are logged to `blog_poster.log` with:
- Timestamps
- Operation details
- Success/failure status
- Error messages with stack traces

View logs:
```bash
tail -f blog_poster.log
```

## Security Best Practices

1. **Never commit credentials**:
   - `config.json`, `.env`, `credentials.json`, `token.json` are git-ignored
   - Always use `.example` files for documentation

2. **Use Application Passwords**:
   - Never use your main WordPress admin password
   - Create separate application passwords for this tool

3. **Rotate API Keys**:
   - Regularly rotate Flickr API keys
   - Regenerate WordPress application passwords periodically

4. **Restrict Permissions**:
   - Use WordPress accounts with minimum required permissions
   - Restrict Google Drive access to specific folders

## Advanced Configuration

### Custom Categories and Tags

Modify `wordpress_handler.py` to map keywords to categories:

```python
# In create_post method
category_map = {
    'auto repair': [1, 2],  # Category IDs
    'car maintenance': [2, 3]
}
```

### Custom Image Processing

Modify `image_handler.py` to customize:
- Image search parameters
- Image size preferences
- Download location
- Alt text generation

### Watch Mode Interval

Change check interval in `blog_poster.py`:

```python
check_interval = 600  # 10 minutes instead of 5
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Future Enhancements (Roadmap)

- [ ] Scheduling: Set publish date/time
- [ ] Batch processing: Process multiple blogs at once
- [ ] AI image selection: Use Claude vision for best image picks
- [ ] Internal link suggestions: AI-recommended internal links
- [ ] SEO scoring: Pre-publish SEO checklist
- [ ] Email notifications: Alert on successful posts
- [ ] Analytics integration: Track performance
- [ ] Multi-platform support: Support for other CMSs

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check the troubleshooting section
- Review log files for detailed error messages

## Changelog

### Version 1.0.0 (Initial Release)
- Google Drive integration
- Document parsing with SEO metadata
- Flickr image search and insertion
- WordPress REST API posting
- Multi-client support
- Preview and approval workflow
- Comprehensive logging
- CLI with multiple modes

---

**Time saved per blog**: 15-20 minutes
**Monthly time savings**: 5+ hours (with 20 blogs/month)
**Scale**: Increases with more clients
