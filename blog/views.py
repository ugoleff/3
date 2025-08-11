from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import CommentForm, CustomUserCreationForm, PostForm
from .models import Comment, Post, Subscription, Tag


class RegisterView(View):
    """
    Handles user registration.

    Allows new users to create an account. On successful registration,
    the user is automatically logged in and redirected to the post list.
    """

    template_name = "registration/register.html"

    def get(self, request, *args, **kwargs):
        """
        Handles GET requests by displaying the registration form.

        Args:
            request: The HttpRequest object.
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
            HttpResponse: Renders the registration page with an empty form.
        """
        form = CustomUserCreationForm()
        return render(
            request,
            self.template_name,
            {"form": form, "page_title": "Регистрация"},
        )

    def post(self, request, *args, **kwargs):
        """
        Handles POST requests by processing the registration form.

        If the form is valid, a new user is created and logged in.
        A success message is displayed, and the user is redirected.
        If the form is invalid, the registration page is re-rendered
        with the form and error messages.

        Args:
            request: The HttpRequest object containing form data.
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Returns:
            HttpResponse: Redirects on success, or re-renders the form on failure.
        """
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request, "Регистрация прошла успешно! Добро пожаловать!"
            )
            return redirect("blog:post_list")
        return render(
            request,
            self.template_name,
            {"form": form, "page_title": "Регистрация"},
        )


class PostListView(ListView):
    """
    Displays a list of public blog posts.

    Posts are paginated and ordered by creation date (newest first).
    """

    model = Post
    template_name = "blog/post_list.html"
    context_object_name = "posts"
    paginate_by = 10

    def get_queryset(self):
        """
        Returns the queryset for public posts.

        Filters posts to include only those marked as public,
        optimizes database queries using `select_related` for the author
        and `prefetch_related` for tags, and orders them by creation date.

        Returns:
            QuerySet: A queryset of public Post objects.
        """
        return (
            Post.objects.filter(is_public=True)
            .select_related("author")
            .prefetch_related("tags")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Sets the `page_title` for the post list page.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Главная страница"
        return context


class PostDetailView(DetailView):
    """
    Displays a single blog post with its details and comments.

    Allows viewing of public posts, or posts by the current user.
    Handles visibility for posts marked as "private_on_request".
    """

    model = Post
    template_name = "blog/post_detail.html"
    context_object_name = "post"

    def get_queryset(self):
        """
        Returns the queryset for viewing a specific post.

        Filters posts based on their visibility status and the logged-in user.
        Authenticated users can see:
        - Public posts.
        - Their own posts (regardless of public/private status).
        - Posts that are explicitly *not* "private_on_request".

        Unauthenticated users can only see public posts.
        Database queries are optimized using `select_related` and `prefetch_related`.

        Returns:
            QuerySet: A queryset for Post objects.
        """
        qs = (
            super()
            .get_queryset()
            .select_related("author")
            .prefetch_related("tags", "comments__author")
        )
        if self.request.user.is_authenticated:
            return qs.filter(
                Q(is_public=True)
                | Q(author=self.request.user)
                | Q(is_private_on_request=False)
            )
        return qs.filter(is_public=True)

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Includes comments related to the post, a comment form, and the page title.
        If a post is "private_on_request" and the viewer is not the author,
        an error message is displayed (this is a basic implementation).

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        post = self.get_object()
        if (
            not post.is_public
            and post.is_private_on_request
            and post.author != self.request.user
        ):
            messages.error(
                self.request, "Этот пост доступен только по запросу автора."
            )

        context["comments"] = post.comments.all().order_by("created_at")
        context["comment_form"] = CommentForm()
        context["page_title"] = post.title
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    """
    Allows authenticated users to create new blog posts.
    """

    model = Post
    form_class = PostForm
    template_name = "blog/post_form.html"
    success_url = reverse_lazy("blog:post_list")

    def form_valid(self, form):
        """
        Handles valid form submissions.

        Sets the post author to the currently logged-in user and displays
        a success message.

        Args:
            form (PostForm): The valid form instance.

        Returns:
            HttpResponse: The result of the parent class's form_valid method.
        """
        form.instance.author = self.request.user
        messages.success(self.request, "Пост успешно создан!")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Sets titles and button text for the post creation form.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Создать новый пост"
        context["form_title"] = "Создание нового поста"
        context["submit_button_text"] = "Опубликовать"
        return context


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """
    Allows the author of a post to update its content.
    """

    model = Post
    form_class = PostForm
    template_name = "blog/post_form.html"

    def test_func(self):
        """
        Checks if the current user is the author of the post.

        This is used by UserPassesTestMixin to restrict access.

        Returns:
            bool: True if the user is the author, False otherwise.
        """
        post = self.get_object()
        return self.request.user == post.author

    def form_valid(self, form):
        """
        Handles valid form submissions for updating a post.

        Displays a success message upon successful update.

        Args:
            form (PostForm): The valid form instance.

        Returns:
            HttpResponse: The result of the parent class's form_valid method.
        """
        messages.success(self.request, "Пост успешно обновлен!")
        return super().form_valid(form)

    def get_success_url(self):
        """
        Returns the URL to redirect to after a successful update.

        Redirects to the detail view of the updated post.

        Returns:
            str: The URL for the post detail page.
        """
        return reverse("blog:post_detail", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Sets titles and button text for the post update form.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Редактирование: {self.object.title}"
        context["form_title"] = "Редактирование поста"
        context["submit_button_text"] = "Сохранить изменения"
        return context


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """
    Allows the author of a post to delete it.
    """

    model = Post
    template_name = "blog/post_confirm_delete.html"
    success_url = reverse_lazy("blog:post_list")

    def test_func(self):
        """
        Checks if the current user is the author of the post.

        This is used by UserPassesTestMixin to restrict access.

        Returns:
            bool: True if the user is the author, False otherwise.
        """
        post = self.get_object()
        return self.request.user == post.author

    def form_valid(self, form):
        """
        Handles the confirmation of post deletion.

        Displays a success message after the post is deleted.
        Note: Django's DeleteView calls `delete()` on the object,
        and `form_valid` is called before that if you need to hook in.
        For messaging, `delete()` method of `DeleteView` is usually overridden,
        or `get_success_url` can be used to set messages if `SuccessMessageMixin` is used.
        Here, it's fine as `super().form_valid()` will trigger deletion.

        Args:
            form: The form instance (usually empty for DeleteView).

        Returns:
            HttpResponse: The result of the parent class's form_valid method.
        """
        messages.success(self.request, "Пост успешно удален!")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Sets the page title for the post deletion confirmation page.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Удаление поста: {self.object.title}"
        return context


class AddCommentView(LoginRequiredMixin, CreateView):
    """
    Handles the creation of new comments on a post.

    This view processes the comment form submission.
    The `template_name` is specified but typically this view only handles POST
    requests and redirects, not GET requests for displaying a form.
    """

    model = Comment
    form_class = CommentForm
    template_name = "blog/post_detail.html"

    def form_valid(self, form):
        """
        Handles valid comment form submissions.

        Sets the comment author to the logged-in user and associates
        the comment with the correct post. Displays a success message
        and redirects back to the post detail page.

        Args:
            form (CommentForm): The valid comment form instance.

        Returns:
            HttpResponseRedirect: Redirects to the post detail page.
        """
        form.instance.author = self.request.user
        form.instance.post = get_object_or_404(Post, pk=self.kwargs["pk"])
        form.save()
        messages.success(self.request, "Комментарий успешно добавлен!")
        return redirect("blog:post_detail", pk=self.kwargs["pk"])

    def get_success_url(self):
        """
        Returns the URL to redirect to after successfully adding a comment.

        Redirects to the detail view of the post to which the comment was added.

        Returns:
            str: The URL for the post detail page.
        """
        return reverse("blog:post_detail", kwargs={"pk": self.kwargs["pk"]})


class UserPostListView(ListView):
    """
    Displays a list of posts authored by a specific user.

    If the viewer is the owner of the profile, all their posts are shown.
    Otherwise, only public posts that are not "private_on_request" are shown.
    """

    model = Post
    template_name = "blog/user_post_list.html"
    context_object_name = "posts"
    paginate_by = 10

    def get_queryset(self):
        """
        Returns the queryset for posts by a specific user.

        Filters posts based on the author and visibility rules.
        The profile owner sees all their posts. Other users see only
        public posts by this author that are not marked "private_on_request".

        Returns:
            QuerySet: A queryset of Post objects.
        """
        user = get_object_or_404(User, username=self.kwargs.get("username"))
        if self.request.user == user:
            return (
                Post.objects.filter(author=user)
                .select_related("author")
                .prefetch_related("tags")
                .order_by("-created_at")
            )
        return (
            Post.objects.filter(
                author=user, is_public=True, is_private_on_request=False
            )
            .select_related("author")
            .prefetch_related("tags")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Includes the profile user, page title, and subscription status
        if the viewer is authenticated and not the profile owner.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        profile_user = get_object_or_404(
            User, username=self.kwargs.get("username")
        )
        context["profile_user"] = profile_user
        context["page_title"] = f"Посты пользователя {profile_user.username}"
        if self.request.user.is_authenticated and self.request.user != profile_user:
            context["is_subscribed"] = Subscription.objects.filter(
                subscriber=self.request.user, subscribed_to=profile_user
            ).exists()
        return context


class TagPostListView(ListView):
    """
    Displays a list of public posts associated with a specific tag.
    Posts marked "private_on_request" are excluded.
    """

    model = Post
    template_name = "blog/tag_post_list.html"
    context_object_name = "posts"
    paginate_by = 10

    def get_queryset(self):
        """
        Returns the queryset for posts filtered by a specific tag.

        Filters posts to include only those that are public,
        associated with the given tag, and not "private_on_request".

        Returns:
            QuerySet: A queryset of Post objects.
        """
        tag = get_object_or_404(Tag, name=self.kwargs.get("tag_name"))
        return (
            Post.objects.filter(
                tags=tag, is_public=True, is_private_on_request=False
            )
            .select_related("author")
            .prefetch_related("tags")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Includes the tag name and sets the page title.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        tag_name = self.kwargs.get("tag_name")
        context["tag_name"] = tag_name
        context["page_title"] = f'Посты с тегом "{tag_name}"'
        return context


class SubscribeView(LoginRequiredMixin, View):
    """
    Allows an authenticated user to subscribe to another user.
    """

    def post(self, request, *args, **kwargs):
        """
        Handles POST requests to subscribe to a user.

        Prevents self-subscription and duplicate subscriptions.
        Displays appropriate messages and redirects to the target user's post list.

        Args:
            request: The HttpRequest object.
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments containing 'username'.

        Returns:
            HttpResponseRedirect: Redirects to the user's post list page.
        """
        user_to_subscribe_to = get_object_or_404(
            User, username=self.kwargs.get("username")
        )
        if request.user == user_to_subscribe_to:
            messages.error(request, "Вы не можете подписаться на самого себя.")
        elif Subscription.objects.filter(
            subscriber=request.user, subscribed_to=user_to_subscribe_to
        ).exists():
            messages.info(request, "Вы уже подписаны на этого пользователя.")
        else:
            Subscription.objects.create(
                subscriber=request.user, subscribed_to=user_to_subscribe_to
            )
            messages.success(
                request,
                f"Вы успешно подписались на {user_to_subscribe_to.username}.",
            )
        return redirect(
            "blog:user_posts", username=user_to_subscribe_to.username
        )


class UnsubscribeView(LoginRequiredMixin, View):
    """
    Allows an authenticated user to unsubscribe from another user.
    """

    def post(self, request, *args, **kwargs):
        """
        Handles POST requests to unsubscribe from a user.

        Deletes the subscription if it exists. Displays appropriate messages
        and redirects to the target user's post list.

        Args:
            request: The HttpRequest object.
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments containing 'username'.

        Returns:
            HttpResponseRedirect: Redirects to the user's post list page.
        """
        user_to_unsubscribe_from = get_object_or_404(
            User, username=self.kwargs.get("username")
        )
        subscription = Subscription.objects.filter(
            subscriber=request.user, subscribed_to=user_to_unsubscribe_from
        )
        if subscription.exists():
            subscription.delete()
            messages.success(
                request,
                f"Вы успешно отписались от {user_to_unsubscribe_from.username}.",
            )
        else:
            messages.info(request, "Вы не были подписаны на этого пользователя.")
        return redirect(
            "blog:user_posts", username=user_to_unsubscribe_from.username
        )


class FeedView(LoginRequiredMixin, ListView):
    """
    Displays a feed of posts from users the current user is subscribed to.

    Shows public posts from subscribed authors, excluding those marked
    "private_on_request".
    """

    model = Post
    template_name = "blog/feed.html"
    context_object_name = "posts"
    paginate_by = 10

    def get_queryset(self):
        """
        Returns the queryset for the user's feed.

        Filters posts to include those from subscribed authors that are public
        and not "private_on_request".

        Returns:
            QuerySet: A queryset of Post objects for the feed.
        """
        subscribed_to_users = Subscription.objects.filter(
            subscriber=self.request.user
        ).values_list("subscribed_to", flat=True)
        return (
            Post.objects.filter(
                author__in=subscribed_to_users,
                is_public=True,
                is_private_on_request=False,
            )
            .select_related("author")
            .prefetch_related("tags")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        """
        Adds additional context data for the template.

        Sets the page title. If the feed is empty, a message is added
        to encourage subscriptions.

        Args:
            **kwargs: Arbitrary keyword arguments.

        Returns:
            dict: The context data dictionary.
        """
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Моя лента"
        if not self.get_queryset().exists():
            context["no_feed_message"] = (
                "Ваша лента пуста. Подпишитесь на интересных авторов, "
                "чтобы видеть их посты здесь."
            )
        return context