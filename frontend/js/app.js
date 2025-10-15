/**
 * Main Application Logic
 * Handles tab switching, PWA install, and general UI interactions
 */

class App {
    constructor() {
        this.currentTab = 'event';
        this.deferredPrompt = null;
        this.init();
    }
    
    init() {
        // Initialize tabs
        this.initTabs();
        
        // Initialize PWA install prompt
        this.initPWAInstall();
        
        // Initialize online/offline status
        this.initOnlineStatus();
        
        // Initialize menu (mobile)
        this.initMobileMenu();
        
        // Check for updates
        this.checkForUpdates();
        
        console.log('✅ App initialized');
    }
    
    /**
     * Initialize tab switching
     */
    initTabs() {
        const tabs = document.querySelectorAll('.tab-btn');
        const contents = document.querySelectorAll('.tab-content');
        
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                if (tab.disabled) return;
                
                // Remove active class from all tabs
                tabs.forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                
                // Hide all content
                contents.forEach(c => c.classList.add('hidden'));
                
                // Show selected content
                const tabId = tab.id.replace('tab-', '') + '-tab';
                const targetContent = document.getElementById(tabId);
                if (targetContent) {
                    targetContent.classList.remove('hidden');
                }
                
                // Update current tab
                this.currentTab = tab.id.replace('tab-', '');
                
                // Haptic feedback
                if (navigator.vibrate) {
                    navigator.vibrate(10);
                }
            });
        });
    }
    
    /**
     * Initialize PWA install prompt
     */
    initPWAInstall() {
        const installPrompt = document.getElementById('install-prompt');
        const installBtn = document.getElementById('install-btn');
        const installDismiss = document.getElementById('install-dismiss');
        
        // Check if already installed or dismissed
        if (window.matchMedia('(display-mode: standalone)').matches || 
            localStorage.getItem('pwa-install-dismissed')) {
            return;
        }
        
        // Listen for beforeinstallprompt event
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            this.deferredPrompt = e;
            
            // Show install prompt after 3 seconds
            setTimeout(() => {
                if (installPrompt) {
                    installPrompt.classList.remove('hidden');
                }
            }, 3000);
        });
        
        // Install button click
        if (installBtn) {
            installBtn.addEventListener('click', async () => {
                if (!this.deferredPrompt) return;
                
                this.deferredPrompt.prompt();
                const { outcome } = await this.deferredPrompt.userChoice;
                
                console.log(`PWA install outcome: ${outcome}`);
                
                if (outcome === 'accepted') {
                    console.log('✅ PWA installed');
                }
                
                this.deferredPrompt = null;
                if (installPrompt) {
                    installPrompt.classList.add('hidden');
                }
            });
        }
        
        // Dismiss button click
        if (installDismiss) {
            installDismiss.addEventListener('click', () => {
                if (installPrompt) {
                    installPrompt.classList.add('hidden');
                }
                localStorage.setItem('pwa-install-dismissed', 'true');
            });
        }
        
        // Track when app is installed
        window.addEventListener('appinstalled', () => {
            console.log('✅ PWA successfully installed');
            if (installPrompt) {
                installPrompt.classList.add('hidden');
            }
        });
    }
    
    /**
     * Initialize online/offline status
     */
    initOnlineStatus() {
        const statusIndicator = document.getElementById('status-indicator');
        
        const updateStatus = (isOnline) => {
            if (!statusIndicator) return;
            
            const dot = statusIndicator.querySelector('.w-2');
            const text = statusIndicator.querySelector('span');
            
            if (isOnline) {
                statusIndicator.classList.remove('offline');
                if (dot) dot.classList.add('bg-green-500');
                if (dot) dot.classList.remove('bg-red-500');
                if (text) text.textContent = 'Online';
            } else {
                statusIndicator.classList.add('offline');
                if (dot) dot.classList.remove('bg-green-500');
                if (dot) dot.classList.add('bg-red-500');
                if (text) text.textContent = 'Offline';
            }
        };
        
        // Initial status
        updateStatus(navigator.onLine);
        
        // Listen for online/offline events
        window.addEventListener('online', () => {
            updateStatus(true);
            this.showToast('✅ Back online', 'success');
        });
        
        window.addEventListener('offline', () => {
            updateStatus(false);
            this.showToast('⚠️ You are offline', 'warning');
        });
    }
    
    /**
     * Initialize mobile menu
     */
    initMobileMenu() {
        const menuBtn = document.getElementById('menu-btn');
        
        if (menuBtn) {
            menuBtn.addEventListener('click', () => {
                alert('Menu functionality coming soon!');
            });
        }
    }
    
    /**
     * Check for service worker updates
     */
    checkForUpdates() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.ready.then((registration) => {
                registration.addEventListener('updatefound', () => {
                    const newWorker = registration.installing;
                    
                    newWorker.addEventListener('statechange', () => {
                        if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                            // New version available
                            this.showUpdatePrompt(newWorker);
                        }
                    });
                });
            });
        }
    }
    
    /**
     * Show update prompt
     */
    showUpdatePrompt(worker) {
        const shouldUpdate = confirm('A new version is available. Update now?');
        
        if (shouldUpdate) {
            worker.postMessage({ type: 'SKIP_WAITING' });
            window.location.reload();
        }
    }
    
    /**
     * Show toast notification
     */
    showToast(message, type = 'info') {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = `fixed top-20 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-white font-medium animate-fade-in ${
            type === 'success' ? 'bg-green-500' :
            type === 'error' ? 'bg-red-500' :
            type === 'warning' ? 'bg-yellow-500' :
            'bg-blue-500'
        }`;
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        // Remove after 3 seconds
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new App();
});

