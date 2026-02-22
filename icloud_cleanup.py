#!/usr/bin/env python3
"""
iCloud Video Cleanup
Deletes videos from iCloud that already exist in local folder
"""

import os
import sys
from pathlib import Path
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


def get_local_videos(folder_path):
    """Get set of video filenames in local folder"""
    local_videos = set()
    folder = Path(folder_path)
    
    if not folder.exists():
        print(f"Error: Folder '{folder_path}' does not exist")
        sys.exit(1)
    
    print(f"Scanning local folder: {folder.absolute()}")
    
    # Common video extensions
    video_extensions = {'.mov', '.mp4', '.avi', '.mkv', '.m4v', '.3gp'}
    
    for file in folder.iterdir():
        if file.is_file() and file.suffix.lower() in video_extensions:
            # Only add files that are not empty (0 bytes)
            if file.stat().st_size > 0:
                local_videos.add(file.name)
    
    print(f"Found {len(local_videos)} local videos")
    return local_videos


def find_matching_videos(api, local_videos, dry_run=True):
    """Find videos in iCloud that exist locally"""
    print("\nScanning iCloud Photos for matching videos...")
    
    photos = api.photos.all
    matching_videos = []
    total_videos = 0
    
    for photo in photos:
        if photo.item_type == 'movie':
            total_videos += 1
            filename = photo.filename
            
            if filename in local_videos:
                matching_videos.append(photo)
                if dry_run:
                    print(f"  Found match: {filename}")
    
    print(f"\nTotal videos in iCloud: {total_videos}")
    print(f"Videos that exist locally: {len(matching_videos)}")
    
    return matching_videos


def delete_videos(api, videos_to_delete, dry_run=True):
    """Delete videos from iCloud"""
    if not videos_to_delete:
        print("\nNo videos to delete!")
        return
    
    print(f"\n{'DRY RUN - ' if dry_run else ''}Videos to delete from iCloud:")
    print("=" * 60)
    for video in videos_to_delete:
        print(f"  - {video.filename}")
    print("=" * 60)
    print(f"Total: {len(videos_to_delete)} videos")
    
    if dry_run:
        print("\nThis is a DRY RUN. No videos were deleted.")
        print("Run with --confirm flag to actually delete these videos.")
        return
    
    # Final confirmation
    print("\n⚠️  WARNING: This will permanently delete these videos from iCloud!")
    print("⚠️  Make sure you have verified your local copies are complete and not corrupted.")
    confirmation = input("\nType 'DELETE' to confirm deletion: ")
    
    if confirmation != 'DELETE':
        print("Deletion cancelled.")
        return
    
    # Delete videos
    print("\nDeleting videos from iCloud...")
    deleted = 0
    errors = 0
    
    for video in videos_to_delete:
        try:
            print(f"  Deleting: {video.filename}...", end='', flush=True)
            video.delete()
            deleted += 1
            print(" ✓")
        except Exception as e:
            print(f" ✗ Error: {str(e)}")
            errors += 1
    
    print("\n" + "=" * 60)
    print(f"Deletion complete!")
    print(f"Deleted: {deleted}")
    print(f"Errors: {errors}")


@click.command()
@click.option('--username', '-u', required=True, help='iCloud username/email')
@click.option('--password', '-p', help='iCloud password (will prompt if not provided)')
@click.option('--folder', '-f', required=True, help='Local folder containing downloaded videos')
@click.option('--confirm', is_flag=True, help='Actually delete (otherwise dry-run)')
def main(username, password, folder, confirm):
    """Delete videos from iCloud that already exist in local folder
    
    By default, runs in DRY-RUN mode (shows what would be deleted).
    Use --confirm flag to actually delete videos.
    """
    
    print("iCloud Video Cleanup")
    print("=" * 60)
    
    if not confirm:
        print("⚠️  DRY-RUN MODE - No videos will be deleted")
        print("=" * 60)
    
    # Get password if not provided
    if not password:
        password = click.prompt('iCloud password', hide_input=True)
    
    # Get local videos
    local_videos = get_local_videos(folder)
    
    if not local_videos:
        print("No videos found in local folder. Nothing to do.")
        return
    
    # Authenticate
    print(f"\nAuthenticating as {username}...")
    api = authenticate_icloud(username, password)
    print("✓ Authentication successful\n")
    
    # Find matching videos
    matching_videos = find_matching_videos(api, local_videos, dry_run=not confirm)
    
    # Delete videos
    delete_videos(api, matching_videos, dry_run=not confirm)


if __name__ == '__main__':
    main()
