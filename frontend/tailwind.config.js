/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "Segoe UI", "Roboto", "Arial", "sans-serif"]
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(255,255,255,0.08), 0 10px 30px rgba(0,0,0,0.35)",
        glowStrong: "0 0 0 1px rgba(255,255,255,0.10), 0 18px 60px rgba(0,0,0,0.55)"
      },
      backgroundImage: {
        "radial-premium":
          "radial-gradient(1200px circle at 15% 10%, rgba(99,102,241,0.26), transparent 45%), radial-gradient(900px circle at 80% 20%, rgba(168,85,247,0.22), transparent 48%), radial-gradient(900px circle at 55% 85%, rgba(59,130,246,0.14), transparent 52%)"
      }
    }
  },
  plugins: []
};
