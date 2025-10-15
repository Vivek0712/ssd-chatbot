/**
 * Chat Interface Manager
 * Handles chat UI, API communication, and streaming responses
 */

class ChatInterface {
    constructor() {
        this.messagesContainer = document.getElementById('messages');
        this.messagesWrapper = document.getElementById('messages-wrapper');
        this.userInput = document.getElementById('user-input');
        this.sendBtn = document.getElementById('send-btn');
        this.loadingIndicator = document.getElementById('loading');
        this.clearChatBtn = document.getElementById('clear-chat');
        this.charCount = document.getElementById('char-count');
        this.scrollToBottomBtn = document.getElementById('scroll-to-bottom');
        
        // API Configuration - Update with your actual API Gateway URL
        this.API_ENDPOINT = this.getApiEndpoint();
        
        this.isStreaming = false;
        this.messageHistory = [];
        this.sessionId = this.generateSessionId();
        
        this.init();
    }
    
    /**
     * Get API endpoint from environment or config
     */
    getApiEndpoint() {
        // Check if running locally
        if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
            return 'http://localhost:8080/invocations';
        }
        
        // Production API endpoint - Update this after deployment
        return window.APP_CONFIG?.API_ENDPOINT || '/api/chat';
    }
    
    /**
     * Generate unique session ID
     */
    generateSessionId() {
        const stored = sessionStorage.getItem('scd-session-id');
        if (stored) return stored;
        
        const newId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        sessionStorage.setItem('scd-session-id', newId);
        return newId;
    }
    
    /**
     * Initialize chat interface
     */
    init() {
        // Send button click
        this.sendBtn?.addEventListener('click', () => this.sendMessage());
        
        // Enter key handling
        this.userInput?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Quick chip buttons
        document.querySelectorAll('.quick-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                const query = chip.dataset.query;
                this.userInput.value = query;
                this.sendMessage();
                
                // Haptic feedback
                if (navigator.vibrate) {
                    navigator.vibrate(10);
                }
            });
        });
        
        // Clear chat
        this.clearChatBtn?.addEventListener('click', () => {
            this.clearChat();
        });
        
        // Auto-resize textarea
        this.userInput?.addEventListener('input', () => {
            this.autoResizeTextarea();
            this.updateCharCount();
        });
        
        // Scroll detection
        this.messagesWrapper?.addEventListener('scroll', () => {
            this.handleScroll();
        });
        
        // Scroll to bottom button
        this.scrollToBottomBtn?.addEventListener('click', () => {
            this.scrollToBottom(true);
        });
        
        // Load chat history from session storage
        this.loadChatHistory();
        
        console.log('✅ Chat interface initialized');
    }
    
    /**
     * Send message to agent
     */
    async sendMessage() {
        const message = this.userInput.value.trim();
        if (!message || this.isStreaming) return;
        
        // Validation
        if (message.length > 1000) {
            this.showError('Message too long. Please keep it under 1000 characters.');
            return;
        }
        
        // Add user message to UI
        this.addMessage(message, 'user');
        this.messageHistory.push({ role: 'user', content: message });
        
        // Clear input
        this.userInput.value = '';
        this.autoResizeTextarea();
        this.updateCharCount();
        
        // Disable input during streaming
        this.setInputState(false);
        this.showLoading(true);
        
        try {
            // Check if online
            if (!navigator.onLine) {
                throw new Error('You appear to be offline. Please check your connection.');
            }
            
            // Call backend API with streaming
            await this.streamResponse(message);
            
        } catch (error) {
            console.error('Chat error:', error);
            this.addMessage(
                `Sorry, I encountered an error: ${error.message}. Please try again.`,
                'assistant'
            );
        } finally {
            this.setInputState(true);
            this.showLoading(false);
            this.saveChatHistory();
        }
    }
    
    /**
     * Stream response from API
     */
    async streamResponse(message) {
        try {
            const response = await fetch(this.API_ENDPOINT, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    input: {
                        prompt: message,
                        session_id: this.sessionId
                    }
                })
            });
            
            if (!response.ok) {
                throw new Error(`API request failed: ${response.statusText}`);
            }
            
            // Check if response is streaming
            const contentType = response.headers.get('content-type');
            if (contentType?.includes('application/json')) {
                // Non-streaming response
                const data = await response.json();
                const text = data.output?.message?.content?.[0]?.text || 
                            data.output?.message || 
                            data.result || 
                            'Sorry, I received an unexpected response format.';
                this.addMessage(text, 'assistant');
                this.messageHistory.push({ role: 'assistant', content: text });
                return;
            }
            
            // Handle streaming response
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            
            // Create assistant message container
            const messageId = 'msg-' + Date.now();
            const messageEl = this.createMessageElement('', 'assistant', messageId);
            this.messagesContainer.appendChild(messageEl);
            this.scrollToBottom();
            
            this.isStreaming = true;
            let fullResponse = '';
            let buffer = '';
            
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                
                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                
                // Keep last incomplete line in buffer
                buffer = lines.pop() || '';
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6);
                        if (data === '[DONE]') continue;
                        
                        try {
                            const parsed = JSON.parse(data);
                            if (parsed.token) {
                                fullResponse += parsed.token;
                                this.updateMessage(messageId, fullResponse);
                                this.scrollToBottom();
                            }
                        } catch (e) {
                            // Skip invalid JSON
                        }
                    }
                }
            }
            
            this.isStreaming = false;
            this.messageHistory.push({ role: 'assistant', content: fullResponse });
            
        } catch (error) {
            this.isStreaming = false;
            throw error;
        }
    }
    
    /**
     * Add message to chat
     */
    addMessage(content, role) {
        const messageEl = this.createMessageElement(content, role);
        this.messagesContainer.appendChild(messageEl);
        this.scrollToBottom();
    }
    
    /**
     * Create message element
     */
    createMessageElement(content, role, id = null) {
        const div = document.createElement('div');
        div.className = `message ${role} flex items-start space-x-3`;
        if (id) div.id = id;
        
        const isUser = role === 'user';
        const avatar = isUser ? 'YOU' : 'AI';
        const bgColor = isUser ? 'bg-blue-500' : 'bg-gradient-to-br from-aws-orange to-orange-600';
        const messageBg = isUser 
            ? 'bg-blue-100 dark:bg-blue-900' 
            : 'bg-gray-100 dark:bg-gray-700';
        const alignment = isUser ? 'flex-row-reverse space-x-reverse' : '';
        const bubbleShape = isUser ? 'rounded-tr-none' : 'rounded-tl-none';
        
        div.innerHTML = `
            <div class="flex-shrink-0 w-8 h-8 rounded-full ${bgColor} flex items-center justify-center text-white font-bold text-xs shadow-md">
                ${isUser ? '👤' : '🤖'}
            </div>
            <div class="flex-1 max-w-[85%]">
                <div class="${messageBg} rounded-2xl ${bubbleShape} p-3 shadow-sm">
                    <p class="text-gray-900 dark:text-white text-sm leading-relaxed whitespace-pre-wrap message-content">${this.escapeHtml(content)}</p>
                </div>
                <div class="mt-1 text-xs text-gray-500 dark:text-gray-400 px-3">
                    ${this.formatTime(new Date())}
                </div>
            </div>
        `;
        
        return div;
    }
    
    /**
     * Update message content (for streaming)
     */
    updateMessage(messageId, content) {
        const messageEl = document.getElementById(messageId);
        if (messageEl) {
            const contentEl = messageEl.querySelector('.message-content');
            if (contentEl) {
                // Parse markdown-style links if present
                contentEl.innerHTML = this.formatContent(content);
            }
        }
    }
    
    /**
     * Format message content (parse links, etc.)
     */
    formatContent(text) {
        let formatted = this.escapeHtml(text);
        
        // Convert markdown links [text](url) to HTML
        formatted = formatted.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
        
        // Convert URLs to links
        formatted = formatted.replace(
            /(https?:\/\/[^\s<]+)/g,
            '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>'
        );
        
        return formatted;
    }
    
    /**
     * Show/hide loading indicator
     */
    showLoading(show) {
        if (this.loadingIndicator) {
            this.loadingIndicator.classList.toggle('hidden', !show);
            if (show) this.scrollToBottom();
        }
    }
    
    /**
     * Enable/disable input
     */
    setInputState(enabled) {
        if (this.userInput) this.userInput.disabled = !enabled;
        if (this.sendBtn) this.sendBtn.disabled = !enabled;
    }
    
    /**
     * Auto-resize textarea
     */
    autoResizeTextarea() {
        if (!this.userInput) return;
        this.userInput.style.height = 'auto';
        this.userInput.style.height = Math.min(this.userInput.scrollHeight, 120) + 'px';
    }
    
    /**
     * Update character count
     */
    updateCharCount() {
        if (this.charCount && this.userInput) {
            const count = this.userInput.value.length;
            this.charCount.textContent = count;
            
            // Change color if approaching limit
            if (count > 900) {
                this.charCount.classList.add('text-red-500');
            } else if (count > 700) {
                this.charCount.classList.add('text-yellow-500');
            } else {
                this.charCount.classList.remove('text-red-500', 'text-yellow-500');
            }
        }
    }
    
    /**
     * Scroll to bottom
     */
    scrollToBottom(smooth = true) {
        if (!this.messagesWrapper) return;
        
        const scrollOptions = {
            top: this.messagesWrapper.scrollHeight,
            behavior: smooth ? 'smooth' : 'auto'
        };
        this.messagesWrapper.scrollTo(scrollOptions);
    }
    
    /**
     * Handle scroll events
     */
    handleScroll() {
        if (!this.messagesWrapper || !this.scrollToBottomBtn) return;
        
        const { scrollTop, scrollHeight, clientHeight } = this.messagesWrapper;
        const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
        
        // Show/hide scroll to bottom button
        this.scrollToBottomBtn.classList.toggle('hidden', isNearBottom);
    }
    
    /**
     * Clear chat
     */
    clearChat() {
        if (!confirm('Clear all messages? This cannot be undone.')) return;
        
        if (this.messagesContainer) {
            this.messagesContainer.innerHTML = '';
        }
        
        this.messageHistory = [];
        sessionStorage.removeItem('scd-chat-history');
        
        // Re-add welcome message
        this.addMessage(
            '👋 Welcome to AWS Student Community Day South TN Assistant!\n\n' +
            'I can help you with:\n' +
            '• Event schedule and agenda\n' +
            '• Venue location and directions\n' +
            '• Speaker information\n' +
            '• Registration process\n' +
            '• Code of conduct\n\n' +
            'Ask me anything about the event! Try the quick actions above or type your question below.',
            'assistant'
        );
        
        // Haptic feedback
        if (navigator.vibrate) {
            navigator.vibrate([10, 50, 10]);
        }
    }
    
    /**
     * Save chat history
     */
    saveChatHistory() {
        try {
            sessionStorage.setItem('scd-chat-history', JSON.stringify(this.messageHistory));
        } catch (e) {
            console.warn('Failed to save chat history:', e);
        }
    }
    
    /**
     * Load chat history
     */
    loadChatHistory() {
        try {
            const stored = sessionStorage.getItem('scd-chat-history');
            if (stored) {
                this.messageHistory = JSON.parse(stored);
                // Don't restore UI, just keep history for context
            }
        } catch (e) {
            console.warn('Failed to load chat history:', e);
        }
    }
    
    /**
     * Show error message
     */
    showError(message) {
        alert(message); // Simple for now; can be improved with toast
    }
    
    /**
     * Escape HTML to prevent XSS
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    /**
     * Format timestamp
     */
    formatTime(date) {
        return date.toLocaleTimeString('en-US', { 
            hour: 'numeric', 
            minute: '2-digit' 
        });
    }
}

// Initialize chat when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.chatInterface = new ChatInterface();
});

