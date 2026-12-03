from django.contrib.auth.models import AbstractUser
from django.db import models


class Users(AbstractUser):
    email = models.EmailField(unique=True)

    phone = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True
    )

    security_question = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    security_answer_hash = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    profile_image = models.URLField(
        max_length=500,
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'users'
        managed = True

    def __str__(self):
        return self.username