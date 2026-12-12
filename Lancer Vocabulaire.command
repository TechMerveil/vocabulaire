#!/bin/bash
# Lance le Vocabulaire dans Google Chrome (double-clic depuis le Finder).
# Un petit serveur local (http://localhost) permet à Chrome de retenir l'accès au micro et les réglages.

cd "$(dirname "$0")" || exit 1
PORT=8766
URL="http://localhost:$PORT/vocabulaire.html"
SERVER=""

# python3 est-il vraiment installé ? (sur un Mac neuf, /usr/bin/python3 n'est qu'un raccourci d'installation)
has_python() {
  command -v python3 >/dev/null 2>&1 || return 1
  [ "$(command -v python3)" = "/usr/bin/python3" ] && ! xcode-select -p >/dev/null 2>&1 && return 1
  return 0
}

# Ancienne version du lanceur (serveur sans sauvegarde automatique) encore ouverte : on la remplace
if curl -s "$URL" 2>/dev/null | grep -q "Vocabulaire" && ! curl -s "http://localhost:$PORT/api/backups" 2>/dev/null | grep -q '"ok"'; then
  for PID in $(lsof -ti "tcp:$PORT" -sTCP:LISTEN 2>/dev/null); do
    if ps -p "$PID" -o command= | grep -q "http.server"; then
      echo "Ancien serveur remplacé par la nouvelle version (avec sauvegarde automatique)."
      kill "$PID" 2>/dev/null; sleep 0.5
    fi
  done
fi

if curl -s "$URL" 2>/dev/null | grep -q "Vocabulaire"; then
  echo "Le Vocabulaire est déjà lancé."
elif has_python; then
  python3 serveur.py "$PORT" >/dev/null 2>&1 &
  SERVER=$!
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    curl -s -o /dev/null "$URL" 2>/dev/null && break
    sleep 0.3
  done
else
  echo "Python 3 introuvable : ouverture directe du fichier (le micro sera redemandé à chaque fois)."
  URL="file://$PWD/vocabulaire.html"
fi

if [ -d "/Applications/Google Chrome.app" ] || [ -d "$HOME/Applications/Google Chrome.app" ]; then
  open -a "Google Chrome" "$URL"
else
  echo "Google Chrome n'est pas installé : ouverture dans le navigateur par défaut (la reconnaissance vocale peut ne pas marcher)."
  open "$URL"
fi

if [ -n "$SERVER" ]; then
  echo ""
  echo "  Vocabulaire lancé : $URL"
  echo "  Sauvegardes automatiques : $PWD/sauvegardes"
  echo "  Laissez cette fenêtre ouverte pendant que vous révisez."
  echo "  Pour arrêter : fermez cette fenêtre ou appuyez sur Ctrl+C."
  trap 'kill "$SERVER" 2>/dev/null' EXIT INT TERM HUP
  wait "$SERVER"
fi
