import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: "#2A2D34",
          2: "#3D414C",
        },
        line: {
          DEFAULT: "#E5E7EC",
          2: "#EEF0F4",
        },
        bg: {
          DEFAULT: "#FAFBFC",
          2: "#F4F6F8",
        },
        muted: {
          DEFAULT: "#6B7280",
          2: "#98A1AE",
        },
        sage: {
          DEFAULT: "#4A7C59",
          2: "#386346",
          tint: "#E5EFE8",
          "tint-2": "#F3F8F4",
        },
        cat: {
          vitamin: "#F5C518",
          "vitamin-tint": "#FEF7DD",
          mineral: "#5B8DEF",
          "mineral-tint": "#E6EEFC",
          omega: "#E07B39",
          "omega-tint": "#FBE9DC",
          probiotic: "#9B7EBD",
          "probiotic-tint": "#ECE3F4",
          other: "#98A1AE",
          "other-tint": "#EEF0F4",
        },
        sig: {
          info: "#1E7F5C",
          "info-tint": "#E3F1EA",
          warn: "#C8870B",
          "warn-tint": "#FBF1DC",
          danger: "#B83A3A",
          "danger-tint": "#FBE5E5",
        },
      },
      fontFamily: {
        sans: [
          "Pretendard",
          "-apple-system",
          "BlinkMacSystemFont",
          "system-ui",
          "sans-serif",
        ],
      },
      borderRadius: {
        card: "12px",
        btn: "8px",
      },
    },
  },
  plugins: [],
};

export default config;
