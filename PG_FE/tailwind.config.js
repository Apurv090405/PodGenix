/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/react-app/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // PodGenix Logo-Inspired Brand Colors
        'podgenix': {
          'primary': '#7C6FA6',        // Main purple - logo text
          'secondary': '#9B88D0',       // Brighter purple - sound waves
          'accent': '#C7BCEB',         // Light lavender - accents
          'text-dark': '#4A4A4A',      // Darker gray for better contrast
        },
        // Background Colors - Purple-tinted dark theme
        'podgenix-bg': {
          'primary': '#0A0A0F',         // Very dark purple-black
          'secondary': '#1A1A2E',       // Dark purple-gray
          'tertiary': '#2A2A3E',        // Medium purple-gray
          'card': '#1E1E32',            // Card background
          'hover': '#2A2A4E',           // Hover states
        },
        // Text Colors
        'podgenix-text': {
          'primary': '#ffffff',
          'secondary': '#B8B8D1',       // Purple-tinted gray
          'muted': '#7A7A9A',          // Muted purple-gray
          'accent': '#9B88D0',         // Secondary purple for accents
        },
        // Border Colors
        'podgenix-border': {
          'default': '#3A3A4E',         // Purple-tinted borders
          'light': '#4A4A5E',          // Lighter borders
        },
        // Interactive Colors
        'podgenix-interactive': {
          'hover': '#2A2A4E',          // Hover backgrounds
          'active': '#3A3A5E',         // Active states
          'success': '#7C6FA6',        // Success uses primary purple
          'error': '#D67B7B',          // Soft red for errors
          'warning': '#D4A574',        // Soft orange for warnings
        }
      },
      fontFamily: {
        'inter': ['Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'wave-smooth': 'wave-smooth 1.2s ease-in-out infinite',
        'wave-bounce': 'wave-bounce 1.5s ease-in-out infinite',
        'wave-flow': 'wave-flow 1.8s ease-in-out infinite',
        'logo-wave': 'logo-wave 2s ease-in-out infinite',
        'audio-waveform': 'audio-waveform 0.6s ease-in-out infinite',
        'background-wave': 'background-wave 4s ease-in-out infinite',
        'floating-waves': 'floating-waves 6s ease-in-out infinite',
        'pulse-glow': 'pulse-glow 3s ease-in-out infinite',
        'logo-float': 'logo-float 4s ease-in-out infinite',
        'logo-glow': 'logo-glow 3s ease-in-out infinite',
        'particle-float': 'particle-float 2s ease-in-out infinite',
        'enhanced-shimmer': 'enhanced-shimmer 2s ease-in-out infinite',
        'voice-wave-flow': 'voice-wave-flow 3s ease-in-out infinite',
        'voice-wave-smooth': 'voice-wave-smooth 2.5s ease-in-out infinite',
        'voice-wave-bg': 'voice-wave-bg 4s ease-in-out infinite',
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
      },
      keyframes: {
        'wave-smooth': {
          '0%, 100%': { transform: 'scaleY(1)', opacity: '1' },
          '25%': { transform: 'scaleY(0.4)', opacity: '0.8' },
          '50%': { transform: 'scaleY(0.2)', opacity: '0.6' },
          '75%': { transform: 'scaleY(0.6)', opacity: '0.9' },
        },
        'wave-bounce': {
          '0%, 100%': { transform: 'scaleY(1)' },
          '20%': { transform: 'scaleY(0.2)' },
          '40%': { transform: 'scaleY(0.8)' },
          '60%': { transform: 'scaleY(0.4)' },
          '80%': { transform: 'scaleY(0.9)' },
        },
        'wave-flow': {
          '0%, 100%': { transform: 'scaleY(1) translateY(0)' },
          '25%': { transform: 'scaleY(0.3) translateY(-2px)' },
          '50%': { transform: 'scaleY(0.1) translateY(-4px)' },
          '75%': { transform: 'scaleY(0.7) translateY(-1px)' },
        },
        'logo-wave': {
          '0%, 100%': { transform: 'scaleY(1)', opacity: '0.6' },
          '50%': { transform: 'scaleY(0.3)', opacity: '1' },
        },
        'audio-waveform': {
          '0%, 100%': { transform: 'scaleY(1)', opacity: '1' },
          '20%': { transform: 'scaleY(0.2)', opacity: '0.6' },
          '40%': { transform: 'scaleY(0.8)', opacity: '0.9' },
          '60%': { transform: 'scaleY(0.4)', opacity: '0.7' },
          '80%': { transform: 'scaleY(0.9)', opacity: '1' },
        },
        'background-wave': {
          '0%, 100%': { transform: 'translateY(0px) scaleY(1)', opacity: '0.1' },
          '50%': { transform: 'translateY(-10px) scaleY(1.1)', opacity: '0.2' },
        },
        'floating-waves': {
          '0%, 100%': { transform: 'translateY(0px) rotate(0deg)', opacity: '0.05' },
          '25%': { transform: 'translateY(-20px) rotate(1deg)', opacity: '0.1' },
          '50%': { transform: 'translateY(-10px) rotate(0deg)', opacity: '0.08' },
          '75%': { transform: 'translateY(-30px) rotate(-1deg)', opacity: '0.12' },
        },
        'pulse-glow': {
          '0%, 100%': { opacity: '0.03', transform: 'scale(1)' },
          '50%': { opacity: '0.08', transform: 'scale(1.05)' },
        },
        'logo-float': {
          '0%, 100%': { transform: 'translateY(0px) rotate(0deg)' },
          '25%': { transform: 'translateY(-3px) rotate(1deg)' },
          '50%': { transform: 'translateY(-6px) rotate(0deg)' },
          '75%': { transform: 'translateY(-3px) rotate(-1deg)' },
        },
        'logo-glow': {
          '0%, 100%': { boxShadow: '0 0 20px rgba(124, 111, 166, 0.4)' },
          '50%': { boxShadow: '0 0 30px rgba(124, 111, 166, 0.8), 0 0 40px rgba(155, 136, 208, 0.4)' },
        },
        'particle-float': {
          '0%, 100%': { transform: 'translateY(0px) scale(1)', opacity: '0.6' },
          '50%': { transform: 'translateY(-8px) scale(1.2)', opacity: '1' },
        },
        'enhanced-shimmer': {
          '0%': { backgroundPosition: '-200% 0', opacity: '0' },
          '50%': { opacity: '1' },
          '100%': { backgroundPosition: '200% 0', opacity: '0' },
        },
        'voice-wave-flow': {
          '0%, 100%': { transform: 'translateX(0) scaleY(1)', opacity: '0.6' },
          '25%': { transform: 'translateX(-10px) scaleY(0.8)', opacity: '0.8' },
          '50%': { transform: 'translateX(-20px) scaleY(0.6)', opacity: '1' },
          '75%': { transform: 'translateX(-10px) scaleY(0.9)', opacity: '0.7' },
        },
        'voice-wave-smooth': {
          '0%, 100%': { transform: 'scaleY(1) translateY(0)', opacity: '0.7' },
          '25%': { transform: 'scaleY(0.4) translateY(-5px)', opacity: '0.9' },
          '50%': { transform: 'scaleY(0.2) translateY(-10px)', opacity: '1' },
          '75%': { transform: 'scaleY(0.6) translateY(-3px)', opacity: '0.8' },
        },
        'voice-wave-bg': {
          '0%, 100%': { transform: 'translateX(0) scale(1)', opacity: '0.1' },
          '25%': { transform: 'translateX(-5px) scale(1.02)', opacity: '0.15' },
          '50%': { transform: 'translateX(-10px) scale(1.05)', opacity: '0.2' },
          '75%': { transform: 'translateX(-5px) scale(1.03)', opacity: '0.12' },
        },
      },
    },
  },
  plugins: [],
};
