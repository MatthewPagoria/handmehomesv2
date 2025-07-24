import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

class SupportMessage:
    """Represents a support message"""
    def __init__(self, message_id: str, user_email: str, title: str, body: str, 
                 created_at: str, status: str = 'open', priority: str = 'medium'):
        self.message_id = message_id
        self.user_email = user_email
        self.title = title
        self.body = body
        self.created_at = created_at
        self.status = status  # open, in_progress, resolved, closed
        self.priority = priority  # low, medium, high, urgent
        self.last_updated = created_at
        self.admin_assigned = None
        self.tags = []
        self.unread_by_user = False
        self.unread_by_admin = True
        
    def to_dict(self):
        return {
            'message_id': self.message_id,
            'user_email': self.user_email,
            'title': self.title,
            'body': self.body,
            'created_at': self.created_at,
            'status': self.status,
            'priority': self.priority,
            'last_updated': self.last_updated,
            'admin_assigned': self.admin_assigned,
            'tags': self.tags,
            'unread_by_user': self.unread_by_user,
            'unread_by_admin': self.unread_by_admin
        }
        
    @classmethod
    def from_dict(cls, data: Dict):
        message = cls(
            message_id=data['message_id'],
            user_email=data['user_email'],
            title=data['title'],
            body=data['body'],
            created_at=data['created_at'],
            status=data.get('status', 'open'),
            priority=data.get('priority', 'medium')
        )
        message.last_updated = data.get('last_updated', data['created_at'])
        message.admin_assigned = data.get('admin_assigned')
        message.tags = data.get('tags', [])
        message.unread_by_user = data.get('unread_by_user', False)
        message.unread_by_admin = data.get('unread_by_admin', True)
        return message

class MessageReply:
    """Represents a reply to a support message"""
    def __init__(self, reply_id: str, message_id: str, author_email: str, 
                 body: str, created_at: str, is_admin: bool = False):
        self.reply_id = reply_id
        self.message_id = message_id
        self.author_email = author_email
        self.body = body
        self.created_at = created_at
        self.is_admin = is_admin
        self.is_internal = False  # Internal admin notes
        self.is_automated = False  # Automated system messages
        
    def to_dict(self):
        return {
            'reply_id': self.reply_id,
            'message_id': self.message_id,
            'author_email': self.author_email,
            'body': self.body,
            'created_at': self.created_at,
            'is_admin': self.is_admin,
            'is_internal': self.is_internal,
            'is_automated': self.is_automated
        }
        
    @classmethod
    def from_dict(cls, data: Dict):
        reply = cls(
            reply_id=data['reply_id'],
            message_id=data['message_id'],
            author_email=data['author_email'],
            body=data['body'],
            created_at=data['created_at'],
            is_admin=data.get('is_admin', False)
        )
        reply.is_internal = data.get('is_internal', False)
        reply.is_automated = data.get('is_automated', False)
        return reply

class MessageManager:
    """Manages support messages and replies with JSON file persistence"""
    
    def __init__(self, messages_file: str = "support_messages.json", 
                 replies_file: str = "support_replies.json"):
        self.messages_file = messages_file
        self.replies_file = replies_file
        self.ensure_files_exist()
        
    def ensure_files_exist(self):
        """Ensure message and reply files exist"""
        if not os.path.exists(self.messages_file):
            with open(self.messages_file, 'w') as f:
                json.dump({}, f)
                
        if not os.path.exists(self.replies_file):
            with open(self.replies_file, 'w') as f:
                json.dump({}, f)
    
    def load_messages(self) -> Dict[str, SupportMessage]:
        """Load all messages from file"""
        try:
            with open(self.messages_file, 'r') as f:
                data = json.load(f)
            return {msg_id: SupportMessage.from_dict(msg_data) 
                   for msg_id, msg_data in data.items()}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def save_messages(self, messages: Dict[str, SupportMessage]) -> bool:
        """Save messages to file"""
        try:
            data = {msg_id: msg.to_dict() for msg_id, msg in messages.items()}
            with open(self.messages_file, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving messages: {e}")
            return False
    
    def load_replies(self) -> Dict[str, MessageReply]:
        """Load all replies from file"""
        try:
            with open(self.replies_file, 'r') as f:
                data = json.load(f)
            return {reply_id: MessageReply.from_dict(reply_data) 
                   for reply_id, reply_data in data.items()}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def save_replies(self, replies: Dict[str, MessageReply]) -> bool:
        """Save replies to file"""
        try:
            data = {reply_id: reply.to_dict() for reply_id, reply in replies.items()}
            with open(self.replies_file, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving replies: {e}")
            return False
    
    def create_message(self, user_email: str, title: str, body: str, 
                      priority: str = 'medium') -> Tuple[bool, str]:
        """Create a new support message"""
        try:
            message_id = str(uuid.uuid4())
            created_at = datetime.utcnow().isoformat()
            
            message = SupportMessage(
                message_id=message_id,
                user_email=user_email,
                title=title,
                body=body,
                created_at=created_at,
                priority=priority
            )
            
            messages = self.load_messages()
            messages[message_id] = message
            
            if self.save_messages(messages):
                return True, message_id
            else:
                return False, "Failed to save message"
                
        except Exception as e:
            return False, f"Error creating message: {str(e)}"
    
    def get_user_messages(self, user_email: str) -> List[SupportMessage]:
        """Get all messages for a specific user"""
        messages = self.load_messages()
        user_messages = [msg for msg in messages.values() if msg.user_email == user_email]
        return sorted(user_messages, key=lambda x: x.created_at, reverse=True)
    
    def get_all_messages(self) -> List[SupportMessage]:
        """Get all messages (admin view)"""
        messages = self.load_messages()
        return sorted(messages.values(), key=lambda x: x.created_at, reverse=True)
    
    def get_message(self, message_id: str) -> Optional[SupportMessage]:
        """Get a specific message by ID"""
        messages = self.load_messages()
        return messages.get(message_id)
    
    def get_message_replies(self, message_id: str) -> List[MessageReply]:
        """Get all replies for a specific message"""
        replies = self.load_replies()
        message_replies = [reply for reply in replies.values() if reply.message_id == message_id]
        return sorted(message_replies, key=lambda x: x.created_at)
    
    def create_reply(self, message_id: str, author_email: str, body: str, 
                    is_admin: bool = False, is_internal: bool = False, is_automated: bool = False) -> Tuple[bool, str]:
        """Create a reply to a message"""
        try:
            reply_id = str(uuid.uuid4())
            created_at = datetime.utcnow().isoformat()
            
            reply = MessageReply(
                reply_id=reply_id,
                message_id=message_id,
                author_email=author_email,
                body=body,
                created_at=created_at,
                is_admin=is_admin
            )
            reply.is_internal = is_internal
            reply.is_automated = is_automated
            
            replies = self.load_replies()
            replies[reply_id] = reply
            
            # Update message's last_updated and unread status
            messages = self.load_messages()
            if message_id in messages:
                messages[message_id].last_updated = created_at
                if is_admin:
                    messages[message_id].unread_by_user = True
                    messages[message_id].unread_by_admin = False
                else:
                    messages[message_id].unread_by_admin = True
                    messages[message_id].unread_by_user = False
                
                self.save_messages(messages)
            
            if self.save_replies(replies):
                return True, reply_id
            else:
                return False, "Failed to save reply"
                
        except Exception as e:
            return False, f"Error creating reply: {str(e)}"
    
    def mark_message_read_by_user(self, message_id: str, user_email: str) -> bool:
        """Mark a message as read by the user"""
        messages = self.load_messages()
        if message_id in messages and messages[message_id].user_email == user_email:
            messages[message_id].unread_by_user = False
            return self.save_messages(messages)
        return False
    
    def mark_message_read_by_admin(self, message_id: str) -> bool:
        """Mark a message as read by admin"""
        messages = self.load_messages()
        if message_id in messages:
            messages[message_id].unread_by_admin = False
            return self.save_messages(messages)
        return False
    
    def update_message_status(self, message_id: str, status: str, 
                            admin_email: str = None) -> bool:
        """Update message status"""
        messages = self.load_messages()
        if message_id in messages:
            messages[message_id].status = status
            messages[message_id].last_updated = datetime.utcnow().isoformat()
            if admin_email:
                messages[message_id].admin_assigned = admin_email
            return self.save_messages(messages)
        return False
    
    def get_unread_count_for_user(self, user_email: str) -> int:
        """Get count of unread messages for a user"""
        messages = self.load_messages()
        count = 0
        for msg in messages.values():
            if msg.user_email == user_email and msg.unread_by_user:
                count += 1
        return count
    
    def get_unread_count_for_admin(self) -> int:
        """Get count of unread messages for admin"""
        messages = self.load_messages()
        count = 0
        for msg in messages.values():
            if msg.unread_by_admin:
                count += 1
        return count
    
    def search_messages(self, query: str, user_email: str = None) -> List[SupportMessage]:
        """Search messages by title or body"""
        messages = self.load_messages()
        results = []
        
        for msg in messages.values():
            if user_email and msg.user_email != user_email:
                continue
                
            if (query.lower() in msg.title.lower() or 
                query.lower() in msg.body.lower()):
                results.append(msg)
        
        return sorted(results, key=lambda x: x.created_at, reverse=True)
    
    def get_message_statistics(self) -> Dict:
        """Get message statistics for admin dashboard"""
        messages = self.load_messages()
        
        stats = {
            'total_messages': len(messages),
            'open_messages': 0,
            'in_progress_messages': 0,
            'resolved_messages': 0,
            'closed_messages': 0,
            'unread_by_admin': 0,
            'by_priority': {
                'low': 0,
                'medium': 0,
                'high': 0,
                'urgent': 0
            }
        }
        
        for msg in messages.values():
            if msg.status == 'open':
                stats['open_messages'] += 1
            elif msg.status == 'in_progress':
                stats['in_progress_messages'] += 1
            elif msg.status == 'resolved':
                stats['resolved_messages'] += 1
            elif msg.status == 'closed':
                stats['closed_messages'] += 1
            
            if msg.unread_by_admin:
                stats['unread_by_admin'] += 1
                
            if msg.priority in stats['by_priority']:
                stats['by_priority'][msg.priority] += 1
        
        return stats
    
    def delete_message(self, message_id: str) -> bool:
        """Delete a message and all its replies"""
        messages = self.load_messages()
        replies = self.load_replies()
        
        if message_id in messages:
            # Delete the message
            del messages[message_id]
            
            # Delete all replies to this message
            replies_to_delete = [reply_id for reply_id, reply in replies.items() 
                               if reply.message_id == message_id]
            for reply_id in replies_to_delete:
                del replies[reply_id]
            
            # Save both files
            return self.save_messages(messages) and self.save_replies(replies)
        
        return False
    
    def send_automated_welcome_message(self, message_id: str) -> bool:
        """Send automated welcome message when user creates a new ticket"""
        welcome_body = """Thank you for submitting your support ticket! 

Our support team has received your message and will review it shortly. We typically respond within 24 hours during business days.

In the meantime, here are some helpful resources:
• Check our FAQ section for quick answers to common questions
• Visit our documentation for detailed guides
• Join our community forum for peer support

We appreciate your patience and will get back to you as soon as possible.

Best regards,
HandMeHomes Support Team

---
This is an automated message. Please do not reply to this message directly."""
        
        try:
            success, _ = self.create_reply(
                message_id=message_id,
                author_email="support@handmehomes.com",
                body=welcome_body,
                is_admin=True,
                is_internal=False,
                is_automated=True
            )
            return success
        except Exception as e:
            print(f"Error sending automated welcome message: {e}")
            return False
    
    def send_automated_closure_message(self, message_id: str) -> bool:
        """Send automated closure message when admin closes a ticket"""
        closure_body = """Your support ticket has been marked as CLOSED.

We hope we were able to resolve your issue successfully. If our solution worked for you, no further action is needed.

If you still need assistance or have additional questions:
• Please open a NEW support ticket rather than replying to this closed ticket
• This will ensure your request gets proper attention from our support team
• Include reference to this ticket if it's related: #{ticket_id}

Your feedback is important to us! If you have a moment, please let us know how we did by rating your support experience.

Thank you for using HandMeHomes!

Best regards,
HandMeHomes Support Team

---
This ticket is now CLOSED. Please open a new ticket for any additional support needs.""".format(ticket_id=message_id[:8])
        
        try:
            success, _ = self.create_reply(
                message_id=message_id,
                author_email="support@handmehomes.com",
                body=closure_body,
                is_admin=True,
                is_internal=False,
                is_automated=True
            )
            return success
        except Exception as e:
            print(f"Error sending automated closure message: {e}")
            return False 