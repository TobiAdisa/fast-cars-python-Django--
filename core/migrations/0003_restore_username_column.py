
from django.db import migrations, models
import django.contrib.auth.validators


def populate_usernames(apps, schema_editor):
    Users = apps.get_model('core', 'Users')
    database = schema_editor.connection.alias

    for user in Users.objects.using(database).all().iterator():
        username = user.email.strip() if user.email else ''

        if not username:
            username = f'user_{user.pk}'

        original_username = username
        counter = 1

        while Users.objects.using(database).filter(
                username=username
        ).exists():
            username = f'{original_username}_{counter}'
            counter += 1

        user.username = username
        user.save(using=database, update_fields=['username'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_users_phone_users_security_answer_hash_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='users',
            name='username',
            field=models.CharField(
                max_length=150,
                null=True,
                blank=True
            ),
        ),

        migrations.RunPython(
            populate_usernames,
            migrations.RunPython.noop
        ),

        migrations.AlterField(
            model_name='users',
            name='username',
            field=models.CharField(
                error_messages={
                    'unique': 'A user with that username already exists.'
                },
                help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.',
                max_length=150,
                unique=True,
                validators=[
                    django.contrib.auth.validators.UnicodeUsernameValidator()
                ],
                verbose_name='username',
            ),
        ),
    ]
