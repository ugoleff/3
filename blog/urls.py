from django.urls import path
from . import views

app_name = 'blog'

urlpatterns = [
    # Post views
    path('', views.PostListView.as_view(), name='post_list'), # Homepage
    path('post/<int:pk>/', views.PostDetailView.as_view(), name='post_detail'),
    path('post/new/', views.PostCreateView.as_view(), name='post_create'),
    path('post/<int:pk>/edit/', views.PostUpdateView.as_view(), name='post_edit'),
    path('post/<int:pk>/delete/', views.PostDeleteView.as_view(), name='post_delete'),
    path('post/<int:pk>/comment/', views.AddCommentView.as_view(), name='add_comment'),

    # User-specific views
    path('user/<str:username>/', views.UserPostListView.as_view(), name='user_posts'),
    path('user/<str:username>/subscribe/', views.SubscribeView.as_view(), name='subscribe'),
    path('user/<str:username>/unsubscribe/', views.UnsubscribeView.as_view(), name='unsubscribe'),
    path('feed/', views.FeedView.as_view(), name='feed'),

    # Tag views
    path('tag/<str:tag_name>/', views.TagPostListView.as_view(), name='tag_posts'),

    # Auth views
    path('register/', views.RegisterView.as_view(), name='register'),
    # Login and logout are handled by django.contrib.auth.urls, but we might add custom views if needed.
] 