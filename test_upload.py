#!/usr/bin/env python3
"""
Quick test script to verify file upload functionality
"""
import os
import django
import sys

# Setup Django
sys.path.append('/Users/thavrakchan/Documents/bunhak/chat_app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'chat_app.settings')
django.setup()

from django.contrib.auth.models import User
from chat.models import Message
from django.core.files.uploadedfile import SimpleUploadedFile

def test_file_upload():
    print("Testing file upload functionality...")
    
    # Create test users if they don't exist
    user1, created = User.objects.get_or_create(
        username='testuser1',
        defaults={'email': 'test1@example.com'}
    )
    if created:
        user1.set_password('testpass123')
        user1.save()
        print("Created test user1")
    
    user2, created = User.objects.get_or_create(
        username='testuser2', 
        defaults={'email': 'test2@example.com'}
    )
    if created:
        user2.set_password('testpass123')
        user2.save()
        print("Created test user2")
    
    # Test file upload
    test_file = SimpleUploadedFile(
        "test.txt",
        b"This is a test file content",
        content_type="text/plain"
    )
    
    message = Message.objects.create(
        sender=user1,
        receiver=user2,
        content="Test message with attachment",
        attachment=test_file
    )
    
    print(f"Created message with ID: {message.id}")
    print(f"Attachment URL: {message.attachment.url}")
    print(f"Attachment path: {message.attachment.path}")
    
    # Check if file exists
    if os.path.exists(message.attachment.path):
        print("✅ File upload successful!")
        print(f"File size: {os.path.getsize(message.attachment.path)} bytes")
    else:
        print("❌ File upload failed - file not found")
    
    return message

if __name__ == "__main__":
    try:
        test_file_upload()
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
