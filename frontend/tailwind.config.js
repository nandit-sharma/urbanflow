/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        command: "#07111f",
        panel: "#0d1b2e",
        road: "#1d2633",
        lane: "#354256",
        cyan: "#3dd6d0",
        amber: "#f8c14a",
      },
      boxShadow: {
        glow: "0 0 32px rgba(61, 214, 208, 0.16)",
      },
    },
  },
  plugins: [],
};
