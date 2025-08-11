from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Tag(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Тег")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"


class Post(models.Model):
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    content = models.TextField(verbose_name="Содержимое")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posts", verbose_name="Автор")
    tags = models.ManyToManyField(Tag, related_name="posts", blank=True, verbose_name="Теги")
    is_public = models.BooleanField(default=True, verbose_name="Опубликован")
    is_private_on_request = models.BooleanField(default=False, verbose_name="Доступ по запросу")

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Пост"
        verbose_name_plural = "Посты"
        ordering = ['-created_at']


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments", verbose_name="Пост")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="comments", verbose_name="Автор")
    content = models.TextField(verbose_name="Текст комментария")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата создания")

    def __str__(self):
        return f"Комментарий от {self.author.username} к посту '{self.post.title}'"

    class Meta:
        verbose_name = "Комментарий"
        verbose_name_plural = "Комментарии"
        ordering = ['created_at']


class Subscription(models.Model):
    subscriber = models.ForeignKey(User, related_name='following', on_delete=models.CASCADE, verbose_name="Подписчик")
    subscribed_to = models.ForeignKey(User, related_name='followers', on_delete=models.CASCADE,
                                      verbose_name="Отслеживаемый пользователь")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата подписки")

    class Meta:
        unique_together = ('subscriber', 'subscribed_to')  # Prevents duplicate subscriptions
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subscriber.username} подписан на {self.subscribed_to.username}"
