/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                civil: {
                    900: '#0f172a', // Deep Blue
                    800: '#1e293b',
                    500: '#3b82f6', // Primary Blue
                    400: '#60a5fa',
                    accent: '#0ea5e9', // Sky Blue
                },
                pulse: {
                    red: '#ef4444', // Alert
                    green: '#10b981', // Good Behavior
                    yellow: '#f59e0b', // Warning
                },
                dark: {
                    bg: '#0B0F19', // Premium Dark BG
                    card: '#111827',
                    border: '#1F2937'
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
                display: ['Outfit', 'sans-serif'],
            },
        },
    },
    plugins: [],
}
