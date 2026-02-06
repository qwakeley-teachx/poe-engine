/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Poe Forge - Modern forging/crafting color palette
        'forge-bg': '#0a0a0f',
        'forge-surface': '#12121a',
        'forge-card': '#1a1a25',
        'forge-border': '#2a2a3a',
        'forge-border-light': '#3a3a4a',
        // Primary - Molten orange/gold (forge fire)
        'forge-primary': '#f59e0b',
        'forge-primary-light': '#fbbf24',
        'forge-primary-dark': '#d97706',
        // Accent - Electric blue (magical energy)
        'forge-accent': '#3b82f6',
        'forge-accent-light': '#60a5fa',
        // Secondary colors for mod types
        'forge-prefix': '#8b5cf6',
        'forge-suffix': '#10b981',
        // Text
        'forge-text': '#e4e4eb',
        'forge-text-muted': '#9090a0',
        'forge-text-dim': '#606070',
      },
      backgroundImage: {
        'forge-gradient': 'linear-gradient(135deg, #f59e0b 0%, #ea580c 50%, #dc2626 100%)',
        'forge-gradient-subtle': 'linear-gradient(135deg, rgba(245,158,11,0.1) 0%, rgba(234,88,12,0.05) 100%)',
        'forge-glow': 'radial-gradient(ellipse at center, rgba(245,158,11,0.15) 0%, transparent 70%)',
      },
      boxShadow: {
        'forge': '0 0 20px rgba(245,158,11,0.1)',
        'forge-lg': '0 0 40px rgba(245,158,11,0.15)',
        'forge-glow': '0 0 30px rgba(245,158,11,0.25)',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
