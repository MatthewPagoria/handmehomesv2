// Messages functionality
document.addEventListener('DOMContentLoaded', function() {
    // Load unread message count for authenticated users
    loadUnreadMessageCount();
    
    // Refresh unread count every 30 seconds
    setInterval(loadUnreadMessageCount, 30000);
});

// Function to load unread message count
function loadUnreadMessageCount() {
    // Check if user is admin by looking at the messages link
    const messagesLink = document.querySelector('a[href*="messages"]');
    const isAdmin = messagesLink && messagesLink.getAttribute('href').includes('admin');
    
    const endpoint = isAdmin ? '/api/messages/admin/unread-count' : '/api/messages/unread-count';
    
    fetch(endpoint)
        .then(response => response.json())
        .then(data => {
            const badge = document.getElementById('unread-messages-badge');
            if (badge) {
                if (data.count > 0) {
                    badge.textContent = data.count;
                    badge.style.display = 'inline-block';
                } else {
                    badge.style.display = 'none';
                }
            }
        })
        .catch(error => {
            console.error('Error loading unread message count:', error);
        });
}

// Function to mark messages as read
function markMessageAsRead(messageId) {
    // This will be called when user views a message
    // The server will handle marking as read in the backend
    setTimeout(loadUnreadMessageCount, 1000);
}

// Global function to refresh message count
window.refreshMessageCount = loadUnreadMessageCount; 