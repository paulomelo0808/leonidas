// Gera o tailwind.css. Rode nesta pasta depois de criar classes novas:
//   npx tailwindcss@3.4.17 -i tailwind.entrada.css -o tailwind.css --minify
module.exports = {
  content: ['./index.html', './app.js', './live.js', './spotify.js', './login.js', './leo.js'],
  theme: {
    extend: {
      colors: {
        bgDeep: '#FFFBEA',
        bgCard: '#FFFFFF',
        bgCardHover: '#FFF6CC',
        borderSubtle: '#F2E2A0',
        iceBlue: '#8A5A00',
        iceBlueHover: '#6B4500',
        amberEditorial: '#B4461F',
        emeraldSoft: '#34d399',
        textPrimary: '#241C08',
        textSecondary: '#54491F',
        textMuted: '#776A3C'
      },
      fontFamily: {
        serif: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        sans: ['Nunito', 'system-ui', '-apple-system', 'sans-serif']
      }
    }
  }
};
