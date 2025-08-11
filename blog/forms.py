from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Post, Comment, Tag

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text='Обязательное поле. Укажите действующий адрес электронной почты.')
    first_name = forms.CharField(max_length=30, required=False, help_text='Необязательное поле.')
    last_name = forms.CharField(max_length=150, required=False, help_text='Необязательное поле.')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = "Имя пользователя"
        self.fields['email'].label = "Электронная почта"
        self.fields['first_name'].label = "Имя"
        self.fields['last_name'].label = "Фамилия"
        # Make password help text more informative in Russian
        self.fields['password2'].help_text = 'Введите тот же пароль, что и выше, для проверки.'


class PostForm(forms.ModelForm):
    tags_input = forms.CharField(
        label="Теги (через запятую)",
        required=False,
        help_text="Введите теги, разделяя их запятыми."
    )

    class Meta:
        model = Post
        fields = ['title', 'content', 'is_public', 'is_private_on_request', 'tags_input']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 10}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_private_on_request': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'title': 'Заголовок',
            'content': 'Содержимое поста',
            'is_public': 'Опубликовать (виден всем)',
            'is_private_on_request': 'Приватный пост (только по запросу)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['tags_input'].initial = ', '.join(tag.name for tag in self.instance.tags.all())

    def save(self, commit=True):
        post = super().save(commit=False)
        if commit:
            post.save() # Save the post instance first
            
            # Handle tags
            self.instance.tags.clear() # Clear existing tags before adding new ones
            tags_data = self.cleaned_data.get('tags_input', '')
            if tags_data:
                tag_names = [name.strip() for name in tags_data.split(',') if name.strip()]
                for tag_name in tag_names:
                    tag, created = Tag.objects.get_or_create(name=tag_name)
                    self.instance.tags.add(tag)
        return post


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Напишите ваш комментарий...'}),
        }
        labels = {
            'content': 'Ваш комментарий',
        } 