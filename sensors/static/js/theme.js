// Gestion du thème (sombre/clair)
const ThemeManager = {
    // Clé pour localStorage
    STORAGE_KEY: 'ind_fuel_theme',
    
    // Initialisation
    init: function() {
        const savedTheme = localStorage.getItem(this.STORAGE_KEY);
        const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        
        // Déterminer le thème initial
        let theme = savedTheme;
        if (!theme) {
            theme = systemPrefersDark ? 'dark' : 'light';
        }
        
        this.setTheme(theme);
        this.updateButtons(theme);
        this.setupListeners();
    },
    
    // Appliquer le thème
    setTheme: function(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem(this.STORAGE_KEY, theme);
    },
    
    // Mettre à jour l'état des boutons
    updateButtons: function(activeTheme) {
        document.querySelectorAll('.theme-btn').forEach(btn => {
            const theme = btn.getAttribute('data-theme');
            if (theme === activeTheme) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    },
    
    // Configurer les écouteurs d'événements
    setupListeners: function() {
        document.querySelectorAll('.theme-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const theme = btn.getAttribute('data-theme');
                this.setTheme(theme);
                this.updateButtons(theme);
            });
        });
    },
    
    // Basculer entre les thèmes
    toggle: function() {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
        this.updateButtons(newTheme);
    }
};

// Démarrer au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
    ThemeManager.init();
});