from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator

class User(AbstractUser):
    CUSTOMER = 'customer'
    CONTRACTOR = 'contractor'
    SUPPORT = 'support'
    ADMIN = 'admin'

    ROLE_CHOICES = [
        (CUSTOMER, 'Customer'),    
        (CONTRACTOR, 'Contractor'), 
        (SUPPORT, 'Support'),     
        (ADMIN, 'Admin'),        
    ]

    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default=CUSTOMER,
        verbose_name="Role"
    )
    
    phone_number = models.CharField(
        max_length=15, 
        unique=True, 
        verbose_name="Phone Number"
    )

    # NOTE: 'email' and 'username' are already included in AbstractUser.
    email = models.EmailField(unique=True, verbose_name="Email Address")

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    

class Ad(models.Model):
    # Status Options
    STATUS_OPEN = 'open'
    STATUS_ASSIGNED = 'assigned'
    STATUS_DONE = 'done'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_ASSIGNED, 'Assigned'),
        (STATUS_DONE, 'Done'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    # Core Fields
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100)  # e.g., 'Plumbing', 'Cleaning'
    
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default=STATUS_OPEN
    )

    # Relationships
    # The customer who created the ad
    customer = models.ForeignKey(
        'User', 
        on_delete=models.CASCADE, 
        related_name='created_ads'
    )
    
    # The contractor assigned to the ad (initially null)
    contractor = models.ForeignKey(
        'User', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_ads'
    )

    # Execution Details (Set after assignment)
    execution_date = models.DateTimeField(null=True, blank=True)
    execution_location = models.TextField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"
    
class Ticket(models.Model):
    # Status Options
    STATUS_OPEN = 'open'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_CLOSED = 'closed'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_CLOSED, 'Closed'),
    ]

    # Core Fields
    title = models.CharField(max_length=255)
    message = models.TextField()  # The user's initial inquiry
    
    # The support team's reply. 
    # Requirements state support answers with "just a text".
    response = models.TextField(null=True, blank=True)

    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default=STATUS_OPEN
    )

    # Relationships
    author = models.ForeignKey(
        'User', 
        on_delete=models.CASCADE, 
        related_name='tickets'
    )
    
    # Optional link to an Ad (e.g., reporting a problem with a specific job)
    ad = models.ForeignKey(
        'Ad', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='tickets'
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"
    


class Comment(models.Model):
    # Score must be between 1 and 5
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Rating (1-5)"
    )
    
    text = models.TextField()

    # Relationships
    author = models.ForeignKey(
        'User', 
        on_delete=models.CASCADE, 
        related_name='written_comments'
    )
    
    # The contractor being rated
    contractor = models.ForeignKey(
        'User', 
        on_delete=models.CASCADE, 
        related_name='received_comments'
    )
    
    # The specific job this review is about
    ad = models.ForeignKey(
        'Ad', 
        on_delete=models.CASCADE, 
        related_name='comments'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rating: {self.score} | For: {self.contractor.username}"