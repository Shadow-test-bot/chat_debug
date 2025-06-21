from datetime import datetime
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Message
from .forms import MessageForm
from django.db.models import Q
from django.utils.timezone import make_aware
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from .models import Group, GroupMessage
from .forms import GroupForm
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.template.loader import render_to_string
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.http import HttpResponse
from django.utils.encoding import force_str
from django.shortcuts import get_object_or_404

@login_required
def chat_redirect(request):
    users = User.objects.exclude(id=request.user.id)
    if not users.exists():
        # Handle case where there are no other users, perhaps redirect to a different page
        # or show a message. For now, we'll redirect to a placeholder.
        # You might want to create a specific template for this.
        return redirect('group_list')

    user_last_messages = []
    for user in users:
        last_message = Message.objects.filter(
            (Q(sender=request.user) & Q(receiver=user)) |
            (Q(receiver=request.user) & Q(sender=user))
        ).order_by('-timestamp').first()
        user_last_messages.append({
            'user': user,
            'last_message': last_message
        })
    
    user_last_messages.sort(
        key=lambda x: x['last_message'].timestamp if x['last_message'] else make_aware(datetime(1970, 1, 1)),
        reverse=True
    )
    
    if user_last_messages:
        latest_chat_user = user_last_messages[0]['user']
        return redirect('chat', room_name=latest_chat_user.username)
    else:
        # If no messages, redirect to the first user in the list
        return redirect('chat', room_name=users.first().username)

@login_required
def chat_room(request, room_name):
    search_query = request.GET.get('search', '')
    users = User.objects.exclude(id=request.user.id)
    
    # Handle case where there are no other users
    if not users.exists():
        return render(request, 'chat.html', {
            'room_name': 'No users',
            'chats': [],
            'users': [],
            'user_last_messages': [],
            'search_query': ''
        })

    chats = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver__username=room_name)) |
        (Q(receiver=request.user) & Q(sender__username=room_name))
    )

    if search_query:
        chats = chats.filter(Q(content__icontains=search_query))  

    chats = chats.order_by('timestamp') 
    user_last_messages = []

    for user in users:
        last_message = Message.objects.filter(
            (Q(sender=request.user) & Q(receiver=user)) |
            (Q(receiver=request.user) & Q(sender=user))
        ).order_by('-timestamp').first()

        user_last_messages.append({
            'user': user,
            'last_message': last_message
        })

    # Sort user_last_messages by the timestamp of the last_message in descending order
    user_last_messages.sort(
    key=lambda x: x['last_message'].timestamp if x['last_message'] else make_aware(datetime(1970, 1, 1)),
    reverse=True
)

    # Handle POST requests with file attachments
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        attachment = request.FILES.get('attachment')
        
        # Check if there's content or attachment
        if not content and not attachment:
            return JsonResponse({'error': 'Message content or attachment is required'}, status=400)
        
        try:
            receiver = User.objects.get(username=room_name)
            message = Message(
                sender=request.user,
                receiver=receiver,
                content=content
            )
            
            if attachment:
                message.attachment = attachment
                
            message.save()
            
            # Return JSON response with attachment URL if available
            response_data = {
                'content': message.content,
                'sender': request.user.username,
                'timestamp': message.timestamp.strftime('%H:%M'),
                'success': True
            }
            
            if message.attachment:
                response_data['attachment_url'] = message.attachment.url
                response_data['attachment_name'] = attachment.name
                
            return JsonResponse(response_data)
            
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': f'Failed to save message: {str(e)}'}, status=500)

    try:
        other_user = User.objects.get(username=room_name)
    except User.DoesNotExist:
        return redirect('chat_redirect')
    return render(request, 'chat.html', {
        'room_name': room_name,
        'chats': chats,
        'users': users,
        'user_last_messages': user_last_messages,
        'search_query': search_query,
        'other_user': other_user
    })
def chat_view(request):
    if request.method == 'POST':
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.sender = request.user
            message.save()
            return redirect('chat')
    else:
        form = MessageForm()

    messages = Message.objects.all().order_by('-timestamp')
    return render(request, 'chat/chat.html', {'form': form, 'messages': messages})

@login_required
def group_list(request):
    groups = Group.objects.all()
    return render(request, 'chat/group_list.html', {'groups': groups})

@login_required
def group_chat(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    if request.user not in group.members.all():
        return redirect('group_list')
    messages = GroupMessage.objects.filter(group=group).order_by('timestamp')
    return render(request, 'chat/group_chat.html', {'group': group, 'messages': messages})

@login_required
def send_group_message(request, group_id):
    if request.method == 'POST':
        group = get_object_or_404(Group, id=group_id)
        if request.user in group.members.all():
            content = request.POST.get('message')
            if content:
                GroupMessage.objects.create(group=group, sender=request.user, content=content)
    return redirect('group_chat', group_id=group_id)

@login_required
def create_group(request):
    if request.method == 'POST':
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save()
            group.members.add(request.user)  # Automatically add the creator as a member
            return redirect('group_list')
    else:
        form = GroupForm()
    return render(request, 'chat/create_group.html', {'form': form})

@login_required
def join_group(request, group_id):
    group = get_object_or_404(Group, id=group_id)
    group.members.add(request.user)
    return redirect('group_chat', group_id=group.id)