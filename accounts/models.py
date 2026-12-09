from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    email = models.EmailField(unique=True)
    affiliate_code = models.CharField(max_length=40, unique=True, null=True, blank=True)
    is_simulated = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(Lower('email'), name='unique_email_case_insensitive')]

    @property
    def is_author(self):
        return self.groups.filter(name='Tác giả').exists()

    @property
    def is_affiliate(self):
        return self.groups.filter(name='Affiliate').exists()
