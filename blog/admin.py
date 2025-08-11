from django.contrib import admin
from .models import Post, Tag, Comment, Subscription

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'created_at', 'is_public', 'is_private_on_request')
    list_filter = ('is_public', 'is_private_on_request', 'created_at', 'tags', 'author')
    search_fields = ('title', 'content', 'author__username')
    filter_horizontal = ('tags',)
    date_hierarchy = 'created_at'
    raw_id_fields = ('author',)

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('post', 'author', 'created_at')
    list_filter = ('created_at', 'author')
    search_fields = ('content', 'post__title', 'author__username')
    raw_id_fields = ('post', 'author')

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('subscriber', 'subscribed_to', 'created_at')
    search_fields = ('subscriber__username', 'subscribed_to__username')
    raw_id_fields = ('subscriber', 'subscribed_to')
