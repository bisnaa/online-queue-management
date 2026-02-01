# models.py

from django.db import models

class Event(models.Model):
    name = models.CharField(max_length=255)
    date = models.DateField()
    time = models.TimeField(null=True, blank=True)  # 👈 add this if you want time
    description = models.TextField()
    link = models.URLField(blank=True, null=True)
    photo = models.ImageField(upload_to='event_photos/', max_length=255, blank=True, null=True)
    qr_code = models.ImageField(upload_to='qr_codes/', max_length=255, blank=True, null=True)

    max_tokens = models.PositiveIntegerField(default=100)  # 👈 gets value from form
    created_by = models.ForeignKey('Admin', on_delete=models.CASCADE, related_name='events', null=True, blank=True)

    def __str__(self):
        return self.name




    @property
    def current_token(self):
        """
        Returns the token number of the first waiting participant, or 0 if none exist.
        """
        participant = self.participants.filter(status='waiting').order_by('token').first()
        return participant.token if participant else 0

    @property
    def current_participant(self):
        """
        Returns the first waiting participant object, or None if none exist.
        """
        return self.participants.filter(status='waiting').order_by('token').first()


class Participant(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='participants')
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    token = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default='waiting')  # waiting, cancelled, done

    def __str__(self):
        return f"{self.name} - Token {self.token}"


class Admin(models.Model):
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=10, unique=True)
    password = models.CharField(max_length=128)  # store hashed password recommended
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Admin: {self.name} ({self.phone})"
