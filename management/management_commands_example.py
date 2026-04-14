"""
Django Management Commands for Student Management System

This file can be used to create custom management commands.
Place command files in: management/management/commands/

Example: Create sample data command
"""

# Example command structure:
# management/management/commands/create_sample_data.py

from django.core.management.base import BaseCommand
from management.models import Class, Subject
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Creates sample data for testing'

    def handle(self, *args, **options):
        # Create sample classes
        class1, _ = Class.objects.get_or_create(
            name='Grade 9-A',
            section='A',
            academic_year='2025-2026'
        )
        
        # Create sample subjects
        subject1, _ = Subject.objects.get_or_create(
            name='Mathematics',
            code='MATH101',
            max_marks=100,
            pass_marks=40
        )
        
        subject1.classes.add(class1)
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data')
        )
