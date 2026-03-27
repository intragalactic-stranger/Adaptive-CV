#!/usr/bin/env python3
"""
Migration script to move existing local files to S3 with user isolation
Run this after setting up S3 credentials in .env
"""
import os
import sys
from pathlib import Path
from storage import get_storage
from dotenv import load_dotenv

load_dotenv()

# Directories to migrate
RESUME_DIR = "resumes"
LOGO_DIR = "logos"

# Default user ID for existing files (create a special user for legacy data)
DEFAULT_USER_ID = "legacy_user"


def migrate_directory(directory: str, file_type: str, user_id: str, dry_run: bool = True):
    """Migrate files from local directory to S3"""
    storage = get_storage()
    
    if not storage.available:
        print("❌ S3 not available. Please configure AWS credentials in .env")
        return False
    
    if not os.path.exists(directory):
        print(f"⚠️  Directory {directory} does not exist, skipping...")
        return True
    
    files = [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
    
    if not files:
        print(f"ℹ️  No files found in {directory}")
        return True
    
    print(f"\n📁 Migrating {len(files)} files from {directory}/ to S3...")
    
    success_count = 0
    error_count = 0
    
    for filename in files:
        filepath = os.path.join(directory, filename)
        
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            
            if dry_run:
                print(f"  [DRY RUN] Would upload: {filepath} → users/{user_id}/{file_type}/{filename}")
            else:
                storage.upload_file(
                    user_id=user_id,
                    file_type=file_type,
                    filename=filename,
                    content=content,
                    encrypt=False  # Resume files don't need encryption
                )
                print(f"  ✅ Uploaded: {filename}")
            
            success_count += 1
        
        except Exception as e:
            print(f"  ❌ Failed to migrate {filename}: {e}")
            error_count += 1
    
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Summary: {success_count} succeeded, {error_count} failed")
    return error_count == 0


def main():
    """Main migration function"""
    print("=" * 60)
    print("Adaptive-CV: Local to S3 Migration Script")
    print("=" * 60)
    
    # Parse arguments
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    force = "--force" in sys.argv or "-f" in sys.argv
    
    if dry_run:
        print("\n🔍 DRY RUN MODE: No files will be actually uploaded\n")
    
    # Confirm before proceeding
    if not dry_run and not force:
        print("\n⚠️  This will upload all files from resumes/ and logos/ to S3.")
        print(f"   Target user: {DEFAULT_USER_ID}")
        print(f"   S3 Bucket: {os.getenv('AWS_S3_BUCKET_NAME')}")
        response = input("\nProceed? (yes/no): ")
        
        if response.lower() not in ['yes', 'y']:
            print("❌ Migration cancelled")
            return
    
    # Migrate resumes
    success = migrate_directory(RESUME_DIR, "resumes", DEFAULT_USER_ID, dry_run)
    
    # Migrate logos
    success = success and migrate_directory(LOGO_DIR, "logos", DEFAULT_USER_ID, dry_run)
    
    if success:
        print("\n✅ Migration completed successfully!")
        if not dry_run:
            print("\n💡 You can now safely delete local files:")
            print(f"   rm -rf {RESUME_DIR}/* {LOGO_DIR}/*")
            print("\n   (Keep the directories for compatibility)")
    else:
        print("\n❌ Migration completed with errors")
        sys.exit(1)


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print("""
Usage: python migrate_to_s3.py [OPTIONS]

Options:
  --dry-run, -n   Preview migration without uploading
  --force, -f     Skip confirmation prompt
  --help, -h      Show this help message

Examples:
  python migrate_to_s3.py --dry-run    # Preview what will be migrated
  python migrate_to_s3.py --force      # Migrate without confirmation
  python migrate_to_s3.py              # Interactive migration
        """)
        sys.exit(0)
    
    main()
