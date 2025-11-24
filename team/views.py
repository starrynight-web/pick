from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.urls import reverse
from django.utils.html import strip_tags
from django.template.loader import render_to_string
from workspace.models import Invitation

from workspace.models import (
    Workspace, Membership, ActivityLog,
    Group, GroupMembership
)
from .forms import (
    InviteForm, RoleAssignmentForm,
    GroupForm, GroupMembershipForm
)
from workspace.decorators import workspace_required, workspace_admin_required

User = get_user_model()


@login_required
@workspace_required
def team_management(request, workspace_id):
    
    workspace = get_object_or_404(Workspace, id=workspace_id)
    
    memberships = Membership.objects.filter(workspace=workspace).select_related('user')
    
    user_membership = Membership.objects.get(user=request.user, workspace=workspace)
    
    context = {
        'workspace': workspace,
        'memberships': memberships,
        'user_membership': user_membership,
    }
    
    return render(request, 'team/team.html', context)


# team/views.py - Replace the invite_member function with this improved version
@login_required
@workspace_admin_required
def invite_member(request, workspace_id):
    workspace = get_object_or_404(Workspace, id=workspace_id)
    user_membership = Membership.objects.get(user=request.user, workspace=workspace)
    
    if request.method == 'POST':
        form = InviteForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            role = form.cleaned_data['role']
            
            try:
                # Check if user exists
                invited_user = User.objects.get(email=email)
                
                # Check if user is already a member
                if Membership.objects.filter(user=invited_user, workspace=workspace).exists():
                    messages.warning(request, f"{email} is already a member of this workspace")
                else:
                    # Create invitation for existing user
                    from workspace.models import Invitation
                    invitation, created = Invitation.objects.get_or_create(
                        workspace=workspace,
                        invited_user=invited_user,
                        defaults={
                            'invited_by': request.user,
                            'role': role,
                            'status': 'pending',
                            'expires_at': timezone.now() + timezone.timedelta(days=7)
                        }
                    )
                    
                    if not created:
                        # Update existing invitation
                        invitation.invited_by = request.user
                        invitation.role = role
                        invitation.status = 'pending'
                        invitation.expires_at = timezone.now() + timezone.timedelta(days=7)
                        invitation.save()
                    
                    # Send professional invitation email
                    subject = f"Invitation to join {workspace.name} on PickTask"
                    html_message = render_to_string('emails/invitation_existing_user.html', {
                        'workspace': workspace,
                        'inviter': request.user,
                        'recipient_username': invited_user.username,
                        'role_display': dict(Invitation.ROLE_CHOICES)[role],
                        'accept_url': request.build_absolute_uri(reverse('team:accept_invitation', kwargs={'token': invitation.token})),
                        'reject_url': request.build_absolute_uri(reverse('team:reject_invitation', kwargs={'token': invitation.token}))
                    })
                    plain_message = strip_tags(html_message)
                    
                    send_mail(
                        subject,
                        plain_message,
                        settings.DEFAULT_FROM_EMAIL,
                        [email],
                        html_message=html_message,
                        fail_silently=False,
                    )
                    
                    ActivityLog.objects.create(
                        workspace=workspace,
                        user=request.user,
                        action=f"sent invitation to {invited_user.username} as {role}"
                    )
                    messages.success(request, f"Invitation sent to {invited_user.username}!")
                    
            except User.DoesNotExist:
                # Create invitation for new user
                from workspace.models import Invitation
                invitation = Invitation.objects.create(
                    workspace=workspace,
                    invited_by=request.user,
                    email=email,
                    role=role,
                    status='pending',
                    expires_at=timezone.now() + timezone.timedelta(days=7)
                )
                
                # Send professional invitation email to new user
                subject = f"Join {workspace.name} on PickTask"
                html_message = render_to_string('emails/invitation_new_user.html', {
                    'workspace': workspace,
                    'inviter': request.user,
                    'registration_url': request.build_absolute_uri(reverse('authentication:register'))
                })
                plain_message = strip_tags(html_message)
                
                send_mail(
                    subject,
                    plain_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    html_message=html_message,
                    fail_silently=False,
                )
                
                ActivityLog.objects.create(
                    workspace=workspace,
                    user=request.user,
                    action=f"sent invitation to {email} as {role}"
                )
                messages.success(request, f"Invitation sent to {email}. They'll need to register first.")
                
            return redirect('team:team', workspace_id=workspace_id)
    else:
        form = InviteForm()
    
    context = {
        'workspace': workspace,
        'user_membership': user_membership,
        'form': form,
    }
    return render(request, 'team/invite.html', context)
# team/views.py - Add these views
@login_required
def accept_invitation(request, token):
    try:
        invitation = Invitation.objects.get(token=token, status='pending')
        if invitation.is_expired():
            invitation.status = 'expired'
            invitation.save()
            messages.error(request, "This invitation has expired.")
            return redirect('workspace:home')
        
        # Add user to workspace
        Membership.objects.create(
            user=request.user,
            workspace=invitation.workspace,
            role=invitation.role
        )
        
        # Update invitation status
        invitation.status = 'accepted'
        invitation.save()
        
        # Create activity log
        ActivityLog.objects.create(
            workspace=invitation.workspace,
            user=invitation.invited_by,
            action=f"{request.user.username} accepted invitation to join as {invitation.role}"
        )
        
        messages.success(request, f"You've successfully joined {invitation.workspace.name}!")
        return redirect('workspace:workspace-detail', workspace_id=invitation.workspace.id)
        
    except Invitation.DoesNotExist:
        messages.error(request, "Invalid invitation link.")
        return redirect('workspace:home')

@login_required
def reject_invitation(request, token):
    try:
        invitation = Invitation.objects.get(token=token, status='pending')
        if invitation.is_expired():
            invitation.status = 'expired'
            invitation.save()
            messages.info(request, "This invitation has already expired.")
            return redirect('workspace:home')
        
        # Update invitation status
        invitation.status = 'rejected'
        invitation.save()
        
        # Create activity log
        ActivityLog.objects.create(
            workspace=invitation.workspace,
            user=invitation.invited_by,
            action=f"{invitation.invited_user.username if invitation.invited_user else invitation.email} declined invitation"
        )
        
        messages.info(request, f"You've declined the invitation to join {invitation.workspace.name}.")
        return redirect('workspace:home')
        
    except Invitation.DoesNotExist:
        messages.error(request, "Invalid invitation link.")
        return redirect('workspace:home')

@login_required
@workspace_admin_required
def edit_role(request, workspace_id, membership_id):

    workspace = get_object_or_404(Workspace, id=workspace_id)
    membership = get_object_or_404(Membership, id=membership_id, workspace=workspace)

    if membership.user == request.user:
        messages.error(request, "You cannot change your own role")
        return redirect('team:team', workspace_id=workspace_id)
    
    if request.method == 'POST':
        form = RoleAssignmentForm(request.POST, instance=membership)
        if form.is_valid():
            form.save()
   
            ActivityLog.objects.create(
                workspace=workspace,
                user=request.user,
                action=f"updated {membership.user.username}'s role to {membership.get_role_display()}"
            )
            
            messages.success(request, f"Updated {membership.user.username}'s role to {membership.get_role_display()}")
            return redirect('team:team', workspace_id=workspace_id)
    else:
        form = RoleAssignmentForm(instance=membership)
    
    context = {
        'workspace': workspace,
        'membership': membership,
        'form': form,
    }
    return render(request, 'team/roles.html', context)


@login_required
@workspace_admin_required
def remove_member(request, workspace_id, membership_id):
    
    workspace = get_object_or_404(Workspace, id=workspace_id)
    membership = get_object_or_404(Membership, id=membership_id, workspace=workspace)
   
    if membership.user == request.user:
        messages.error(request, "You cannot remove yourself from the workspace")
        return redirect('team:team', workspace_id=workspace_id)
    
    admin_count = Membership.objects.filter(workspace=workspace, role='admin').count()
    if membership.role == 'admin' and admin_count <= 1:
        messages.error(request, "Cannot remove the last admin from workspace")
        return redirect('team:team', workspace_id=workspace_id)
    
    user_email = membership.user.email
    membership.delete()
    
    ActivityLog.objects.create(
        workspace=workspace,
        user=request.user,
        action=f"removed {user_email} from workspace"
    )
    
    messages.success(request, f"Removed {user_email} from workspace")
    return redirect('team:team', workspace_id=workspace_id)


@login_required
@workspace_required
def groups(request, workspace_id):
   
    workspace = get_object_or_404(Workspace, id=workspace_id)
    groups_list = Group.objects.filter(workspace=workspace).prefetch_related('memberships__user')
    
    user_membership = Membership.objects.get(user=request.user, workspace=workspace)
    
    if request.method == 'POST':
        if user_membership.role != 'admin':
            messages.error(request, "Only admins can create groups.")
            return redirect('team:groups', workspace_id=workspace_id)
            
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.workspace = workspace
            group.created_by = request.user
            group.save()
           
            ActivityLog.objects.create(
                workspace=workspace,
                user=request.user,
                action=f"created group '{group.name}'"
            )
            
            messages.success(request, f"Group '{group.name}' created successfully!")
            return redirect('team:groups', workspace_id=workspace_id)
    else:
        form = GroupForm()
    
    context = {
        'workspace': workspace,
        'groups': groups_list,
        'user_membership': user_membership,
        'form': form,
    }
    return render(request, 'team/groups.html', context)


@login_required
@workspace_admin_required
def group_detail(request, workspace_id, group_id):

    workspace = get_object_or_404(Workspace, id=workspace_id)
    group = get_object_or_404(Group, id=group_id, workspace=workspace)
  
    workspace_members = User.objects.filter(
        memberships__workspace=workspace
    ).exclude(
        group_memberships__group=group
    ).distinct()
    
    if request.method == 'POST':
        if 'add_member' in request.POST:
            member_form = GroupMembershipForm(request.POST, workspace=workspace)
            if member_form.is_valid():
                group_membership = member_form.save(commit=False)
                group_membership.group = group
                group_membership.added_by = request.user
                group_membership.save()
                
                ActivityLog.objects.create(
                    workspace=workspace,
                    user=request.user,
                    action=f"added {group_membership.user.username} to group '{group.name}'"
                )
                
                messages.success(request, f"Added {group_membership.user.username} to group")
                return redirect('team:group-detail', workspace_id=workspace_id, group_id=group_id)
        elif 'update_group' in request.POST:
            group_form = GroupForm(request.POST, instance=group)
            if group_form.is_valid():
                group_form.save()
                
                ActivityLog.objects.create(
                    workspace=workspace,
                    user=request.user,
                    action=f"updated group '{group.name}'"
                )
                
                messages.success(request, f"Group '{group.name}' updated successfully!")
                return redirect('team:group-detail', workspace_id=workspace_id, group_id=group_id)
    else:
        member_form = GroupMembershipForm(workspace=workspace)
        group_form = GroupForm(instance=group)
    
    context = {
        'workspace': workspace,
        'group': group,
        'workspace_members': workspace_members,
        'member_form': member_form,
        'group_form': group_form,
    }
    return render(request, 'team/group_detail.html', context)


@login_required
@workspace_admin_required
def remove_group_member(request, workspace_id, group_id, membership_id):
 
    workspace = get_object_or_404(Workspace, id=workspace_id)
    group = get_object_or_404(Group, id=group_id, workspace=workspace)
    group_membership = get_object_or_404(GroupMembership, id=membership_id, group=group)
    
    user_email = group_membership.user.email
    group_membership.delete()
    
    ActivityLog.objects.create(
        workspace=workspace,
        user=request.user,
        action=f"removed {user_email} from group '{group.name}'"
    )
    
    messages.success(request, f"Removed {user_email} from {group.name}")
    return redirect('team:group-detail', workspace_id=workspace_id, group_id=group_id)


@login_required
@workspace_admin_required
def delete_group(request, workspace_id, group_id):
 
    workspace = get_object_or_404(Workspace, id=workspace_id)
    group = get_object_or_404(Group, id=group_id, workspace=workspace)
    group_name = group.name
    
    group.delete()
    
    ActivityLog.objects.create(
        workspace=workspace,
        user=request.user,
        action=f"deleted group '{group_name}'"
    )
    
    messages.success(request, f"Group '{group_name}' deleted successfully")
    return redirect('team:groups', workspace_id=workspace_id)