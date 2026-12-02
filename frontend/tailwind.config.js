/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060d1b",
          900: "#0b1528",
          800: "#111f38",
          700: "#192b4d",
        },
      },
    },
  },
  plugins: [],
};
