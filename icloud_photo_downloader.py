#!/usr/bin/env python3
"""
iCloud Photos Downloader
Downloads all photos from iCloud Photos at original resolution and optionally deletes them
"""

import os
import sys
import time
from pathlib import Path
import requests
from pyicloud import PyiCloudService
from pyicloud.exceptions import PyiCloudFailedLoginException
import click


def authenticate_icloud(username, password=None):
    """Authenticate with iCloud service"""
    try:
        if password:
            api = PyiCloudService(username, password)
        else:
            api = PyiCloudService(username)
        
        # Handle 2FA if required
        if api.requires_2fa:
            print("Two-factor authentication required.")
            code = input("Enter the code you received on your trusted device: ")
            result = api.validate_2fa_code(code)
            
            if not result:
                print("Failed to verify security code")
                sys.exit(1)
            
            if not api.is_trusted_session:
                print("Session is not trusted. Requesting trust...")
                result = api.trust_session()
                if not result:
                    print("Failed to request trust. You may need to re-authenticate.")
        
        # Handle 2SA (2-step authentication)
        elif api.requires_2sa:
            print("Two-step authentication required.")
            devices = api.trusted_devices
            
            for i, device in enumerate(devices):
                print(f"{i}: {device.get('deviceName', 'Unknown device')} "
                      f"({device.get('phoneNumber', 'No number')})")
            
            device_index = int(input("Select device index: "))
            device = devices[device_index]
            
            if not api.send_verification_code(device):
                print("Failed to send verification code")
                sys.exit(1)
            
            code = input("Enter verification code: ")
            if not api.validate_verification_code(device, code):
                print("Failed to verify code")
                sys.exit(1)
        
        return api
    
    except PyiCloudFailedLoginException:
        print("Failed to authenticate. Please check your credentials.")
        sys.exit(1)


def download_photos(api, output_dir, auto_delete=False, limit=None):
    """Download all photos from iCloud Photos"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print("Accessing iCloud Photos...")
    photos = api.photos.all
    
    print("Starting download (skipping count for faster start)...\n")
    
    # Download photos
    downloaded = 0
    skipped = 0
    errors = 0
    deleted = 0
    delete_errors = 0
    processed = 0
    photos_to_delete = []
    
    for photo in photos:
        if photo.item_type == 'image':  # Only photos, not videos
            processed += 1
            
            try:
                # Get original filename
                filename = photo.filename
                filepath = output_path / filename
                
                # Skip if already exists
                if filepath.exists() and filepath.stat().st_size > 0:
                    print(f"Skipping (already exists): {filename}")
                    skipped += 1
                    if auto_delete:
                        # Add to delete list if successful download already exists
                        photos_to_delete.append(photo)
                    continue
                
                print(f"\n[Photo #{processed}] Starting download: {filename}")
                sys.stdout.flush()
                
                # Download file in original quality
                start_time = time.time()
                print("  Downloading (original quality)...", end='', flush=True)
                
                # Get download object - photo.download() uses original version by default
                # This downloads the full-resolution, uncompressed original file
                download = photo.download()
                
                # Handle different download types
                if isinstance(download, bytes):
                    # Download returned bytes directly - just write it
                    with open(filepath, 'wb') as f:
                        f.write(download)
                    
                    elapsed_time = time.time() - start_time
                    downloaded += 1
                    file_size_mb = len(download) / (1024 * 1024)
                    avg_speed = (len(download) / elapsed_time / (1024 * 1024)) if elapsed_time > 0 else 0
                    print(f"\r  ✓ Complete: {file_size_mb:.1f} MB in {elapsed_time:.1f}s @ {avg_speed:.2f} MB/s" + " " * 20)
                    
                else:
                    # Download returned response object - stream it
                    if hasattr(download, 'raw'):
                        response = download.raw
                        content_length = response.headers.get('content-length')
                        total_size = int(content_length) if content_length else None
                    else:
                        response = download
                        total_size = None
                    
                    if total_size:
                        print(f"\r  File size: {total_size / (1024 * 1024):.1f} MB" + " " * 20)
                    
                    # Save to file with progress
                    bytes_downloaded = 0
                    chunk_size = 256 * 1024  # 256KB chunks
                    last_print = time.time()
                    
                    with open(filepath, 'wb') as f:
                        print("  Progress: 0.0%", end='', flush=True)
                        
                        while True:
                            chunk = response.read(chunk_size)
                            if not chunk:
                                break
                            
                            f.write(chunk)
                            bytes_downloaded += len(chunk)
                            
                            # Update progress
                            current_time = time.time()
                            if current_time - last_print >= 0.5:
                                elapsed_time = current_time - start_time
                                if elapsed_time > 0:
                                    speed = bytes_downloaded / elapsed_time
                                    speed_mb = speed / (1024 * 1024)
                                    
                                    if total_size:
                                        progress = (bytes_downloaded / total_size) * 100
                                        mb_downloaded = bytes_downloaded / (1024 * 1024)
                                        mb_total = total_size / (1024 * 1024)
                                        print(f"\r  Progress: {progress:.1f}% ({mb_downloaded:.1f}/{mb_total:.1f} MB) @ {speed_mb:.2f} MB/s", end='', flush=True)
                                    else:
                                        mb_downloaded = bytes_downloaded / (1024 * 1024)
                                        print(f"\r  Progress: {mb_downloaded:.1f} MB @ {speed_mb:.2f} MB/s", end='', flush=True)
                                
                                last_print = current_time
                    
                    elapsed_time = time.time() - start_time
                    downloaded += 1
                    file_size_mb = bytes_downloaded / (1024 * 1024)
                    avg_speed = (bytes_downloaded / elapsed_time / (1024 * 1024)) if elapsed_time > 0 else 0
                    print(f"\r  ✓ Complete: {file_size_mb:.1f} MB in {elapsed_time:.1f}s @ {avg_speed:.2f} MB/s" + " " * 20)
                
                # Verify file exists and is not empty before marking for deletion
                if auto_delete and filepath.exists() and filepath.stat().st_size > 0:
                    photos_to_delete.append(photo)
                
                if limit and downloaded >= limit:
                    print(f"\nReached download limit of {limit}")
                    break
                    
            except Exception as e:
                print(f"\n  ✗ Error downloading {photo.filename}: {str(e)}")
                import traceback
                traceback.print_exc()
                errors += 1
                continue
    
    # Delete from iCloud if requested
    if auto_delete and photos_to_delete:
        print("\n" + "="*60)
        print(f"Deleting {len(photos_to_delete)} photos from iCloud...")
        print("="*60)
        
        for photo in photos_to_delete:
            try:
                print(f"  Deleting: {photo.filename}...", end='', flush=True)
                photo.delete()
                deleted += 1
                print(" ✓")
            except Exception as e:
                print(f" ✗ Error: {str(e)}")
                delete_errors += 1
    
    print("\n" + "="*60)
    if processed == 0:
        print("No photos found in your iCloud Photos library")
    else:
        print(f"Download complete!")
        print(f"Total photos found: {processed}")
        print(f"Downloaded: {downloaded}")
        print(f"Skipped: {skipped}")
        print(f"Errors: {errors}")
        if auto_delete:
            print(f"Deleted from iCloud: {deleted}")
            print(f"Delete errors: {delete_errors}")
        print(f"Output directory: {output_path.absolute()}")


@click.command()
@click.option('--username', '-u', required=True, help='iCloud username/email')
@click.option('--password', '-p', help='iCloud password (will prompt if not provided)')
@click.option('--output', '-o', default='./downloads', help='Output directory for photos')
@click.option('--limit', '-l', type=int, help='Limit number of photos to download')
@click.option('--delete', '-d', is_flag=True, help='Delete from iCloud after successful download')
def main(username, password, output, limit, delete):
    """Download all photos from iCloud Photos at original resolution
    
    Use --delete flag to automatically delete photos from iCloud after successful download.
    """
    
    print("iCloud Photos Downloader")
    print("="*60)
    
    if delete:
        print("⚠️  AUTO-DELETE MODE: Photos will be deleted from iCloud after download")
        print("="*60)
        confirm = input("Type 'YES' to confirm: ")
        if confirm != 'YES':
            print("Cancelled.")
            sys.exit(0)
    
    # Get password if not provided
    if not password:
        password = click.prompt('iCloud password', hide_input=True)
    
    # Authenticate
    print(f"Authenticating as {username}...")
    api = authenticate_icloud(username, password)
    print("✓ Authentication successful\n")
    
    # Download photos
    download_photos(api, output, auto_delete=delete, limit=limit)


if __name__ == '__main__':
    main()
