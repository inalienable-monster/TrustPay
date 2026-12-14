/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "var(--bg-canvas)",
        surface: "var(--bg-surface)",
        subtle: "var(--bg-subtle)",
        hoverSurface: "var(--bg-hover)",
        borderDefault: "var(--border-default)",
        borderStrong: "var(--border-strong)",
        textPrimary: "var(--text-primary)",
        textSecondary: "var(--text-secondary)",
        textMuted: "var(--text-muted)",
        accentPrimary: "var(--accent-primary)",
        accentHover: "var(--accent-primary-hover)",
        accentSubtleBg: "var(--accent-subtle-bg)",
        accentSubtleBorder: "var(--accent-subtle-border)",
        statusLow: "var(--status-low)",
        statusMedium: "var(--status-medium)",
        statusHigh: "var(--status-high)",
      },
      fontFamily: {
        display: ["Manrope", "Inter", "system-ui", "-apple-system", "sans-serif"],
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        sm: "4px",
        md: "6px",
      },
    },
  },
  plugins: [],
};
