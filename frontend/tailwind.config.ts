import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bgPrimary: '#0A0A0F',
        bgSecondary: '#12121A',
        bgTertiary: '#1A1A28',
        textPrimary: '#F0EDE8',
        textSecondary: '#8A8690',
        accentPrimary: '#C8A87C',
        accentSecondary: '#7C9CA8',
        accentDanger: '#C87C7C',
        accentSuccess: '#7CC88A'
      }
    }
  },
  plugins: []
};

export default config;
