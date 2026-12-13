/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        sans: ['"Inter"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      colors: {
        obsidian: {
          950: '#040712',
          900: '#0A0F1F',
          800: '#0F172A',
        },
        cyanGlow: '#38BDF8',
        indigoGlow: '#818CF8',
        violetGlow: '#A855F7',
        emeraldSafe: '#34D399',
        amberWarn: '#FBBF24',
        roseVuln: '#FB7185',
      },
    },
  },
  plugins: [],
};
