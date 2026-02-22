# iCloud Downloader
n
Download all photos and videos from your iCloud Photos library at original resolution, without compression.

python icloud_video_downloader.py --username <email>

python icloud_cleanup.py -u <email> -f <directory>

python icloud_cleanup.py -u <email> -f <directory> --confirm

python icloud_photo_downloader.py -u <email> -o <directory>

python icloud_photo_downloader.py -u <email> -o <directory> --delete

## Scripts

1. **icloud_video_downloader.py** - Download all videos from iCloud
2. **icloud_photo_downloader.py** - Download all photos from iCloud (with optional auto-delete)
3. **icloud_cleanup.py** - Delete videos from iCloud that already exist locally

## Features

- Download videos or photos separately
- Original resolution (no compression or quality loss)
- Saves each file individually (not in a zip)
- Auto-delete option for photos (frees up iCloud storage)
- Handles 2-factor authentication (2FA) and 2-step authentication (2SA)
- Skips already downloaded files
- Real-time progress tracking with download speed
- Cleanup tool to delete already-downloaded content from iCloud

## Installation

1. Install Python 3.7 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

---

## iCloud Video Downloader

Download all videos from iCloud Photos at original resolution.

### Usage

Basic usage:
```bash
python icloud_video_downloader.py --username your@email.com
```

With all options:
```bash
python icloud_video_downloader.py \
  --username your@email.com \
  --password yourpassword \
  --output ./my_videos \
  --limit 10
```

### Options

- `--username`, `-u`: Your iCloud email address (required)
- `--password`, `-p`: Your iCloud password (will prompt securely if not provided)
- `--output`, `-o`: Directory to save videos (default: `./downloads`)
- `--limit`, `-l`: Limit number of videos to download (optional)

### Examples

Download all videos to default location:
```bash
python icloud_video_downloader.py -u myemail@icloud.com
```

Download to specific folder:
```bash
python icloud_video_downloader.py -u myemail@icloud.com -o C:\Videos\iCloud
```

Download only first 5 videos (for testing):
```bash
python icloud_video_downloader.py -u myemail@icloud.com --limit 5
```

---

## iCloud Photo Downloader

Download all photos from iCloud Photos at original resolution with optional auto-delete.

### Usage

**Download only** (keeps photos in iCloud):
```bash
python icloud_photo_downloader.py --username your@email.com --output C:\Photos\iCloud
```

**Download and delete** (removes from iCloud after successful download):
```bash
python icloud_photo_downloader.py --username your@email.com --output C:\Photos\iCloud --delete
```

### Options

- `--username`, `-u`: Your iCloud email address (required)
- `--password`, `-p`: Your iCloud password (will prompt if not provided)
- `--output`, `-o`: Directory to save photos (default: `./downloads`)
- `--limit`, `-l`: Limit number of photos to download (optional)
- `--delete`, `-d`: Delete from iCloud after successful download (requires confirmation)

### Features

- Downloads original resolution photos (no compression)
- Real-time progress with download speed
- Skips already downloaded photos
- Auto-delete option to free up iCloud storage
- Only deletes photos that were successfully downloaded and verified
- Requires 'YES' confirmation before enabling auto-delete

### Safety

- Files are verified (non-zero size) before being marked for deletion
- Already existing files are not re-downloaded but can still be deleted if `--delete` is used
- Download happens first, deletion only after successful download
- Each file is checked to ensure it's complete before deletion

### Examples

Download first 10 photos for testing:
```bash
python icloud_photo_downloader.py -u myemail@icloud.com --limit 10
```

Download all photos and delete from iCloud (frees up storage):
```bash
python icloud_photo_downloader.py -u myemail@icloud.com -o C:\Photos\iCloud --delete
```

---

## iCloud Cleanup Tool

After downloading videos, you can use the cleanup script to delete them from iCloud (freeing up storage).

### Usage

**Dry-run mode** (shows what would be deleted, doesn't actually delete):
```bash
python icloud_cleanup.py --username your@email.com --folder C:\Users\minhd\Videos\icloud-videos
```

**Actually delete** (with confirmation):
```bash
python icloud_cleanup.py --username your@email.com --folder C:\Users\minhd\Videos\icloud-videos --confirm
```

### Options

- `--username`, `-u`: Your iCloud email address (required)
- `--password`, `-p`: Your iCloud password (will prompt if not provided)
- `--folder`, `-f`: Local folder containing downloaded videos (required)
- `--confirm`: Actually delete videos (without this flag, runs in dry-run mode)

### Safety Features

- **Dry-run by default**: Shows what would be deleted without actually deleting
- **Only deletes videos with matching filenames** in the local folder
- **Skips 0-byte files**: Only considers non-empty local files
- **Requires double confirmation**: Type 'DELETE' to confirm when using `--confirm`
- **Shows detailed list**: Displays all videos that will be deleted before proceeding

### Example Workflow

1. Download all videos:
   ```bash
   python icloud_video_downloader.py -u myemail@icloud.com -o C:\Videos\iCloud
   ```

2. Verify downloads are complete and not corrupted

3. Preview what would be deleted (dry-run):
   ```bash
   python icloud_cleanup.py -u myemail@icloud.com -f C:\Videos\iCloud
   ```

4. Actually delete from iCloud:
   ```bash
   python icloud_cleanup.py -u myemail@icloud.com -f C:\Videos\iCloud --confirm
   ```

⚠️ **Warning**: Deletion is permanent! Make sure your local copies are complete and backed up before deleting from iCloud.

---

## Authentication

All scripts support both 2-factor authentication (2FA) and 2-step authentication (2SA):

- **2FA**: You'll receive a code on your trusted device. Enter it when prompted.
- **2SA**: You'll select a trusted device and receive a verification code.

Your session will be trusted, so you won't need to authenticate every time.

---

## Notes

- All files (photos and videos) are downloaded at their original resolution and quality
- Already downloaded files are automatically skipped
- Large files may take time to download
- Real-time progress shows download speed and completion percentage
- All files are saved individually (not compressed into zip)
- Auto-delete options only delete files that were successfully downloaded and verified

## Troubleshooting

**Authentication fails**: Make sure you're using the correct iCloud credentials. App-specific passwords may be required if you have certain security settings enabled.

**No photos/videos found**: Make sure you have content in your iCloud Photos library and that iCloud Photos is enabled.

**Slow downloads**: This is normal for large files. The scripts download at original quality which means full file sizes.

**Progress not showing**: Some files download very quickly. Progress updates every 0.5 seconds during download.
