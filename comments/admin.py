from django.contrib import admin

from .models import Comment, Reply


class ReplyInline(admin.TabularInline):
    model = Reply
    extra = 0


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'frame', 'created_at', 'text')
    inlines = [ReplyInline]


@admin.register(Reply)
class ReplyAdmin(admin.ModelAdmin):
    list_display = ('comment', 'clinician', 'created_at')
