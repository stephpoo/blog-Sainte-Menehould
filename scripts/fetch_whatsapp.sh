#!/usr/bin/env bash
# Collecte les nouveaux messages et images du groupe WhatsApp "maison"
# via eddmann/whatsapp-cli (basé sur whatsmeow) vers le dossier temporaire inbox/.
#
# Usage :
#   ./scripts/fetch_whatsapp.sh --install      # Installe eddmann/whatsapp-cli
#   ./scripts/fetch_whatsapp.sh --login        # Connexion QR code + liste des groupes
#   ./scripts/fetch_whatsapp.sh --groups       # Liste les groupes pour trouver le JID
#   WHATSAPP_GROUP_JID="12345@g.us" ./scripts/fetch_whatsapp.sh
#   ./scripts/fetch_whatsapp.sh "12345@g.us"   # Exporte messages + images dans inbox/

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
INBOX_DIR="${ROOT_DIR}/inbox"
MEDIA_DIR="${INBOX_DIR}/media"
ENV_FILE="${ROOT_DIR}/.env"

# Ajoute ~/.local/bin au PATH si présent (emplacement par défaut de l'installateur)
if [[ -d "${HOME}/.local/bin" && ":${PATH}:" != *":${HOME}/.local/bin:"* ]]; then
  export PATH="${HOME}/.local/bin:${PATH}"
fi

# Charge .env s'il existe (ex. WHATSAPP_GROUP_JID=...)
if [[ -f "${ENV_FILE}" ]]; then
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
fi

GROUP_JID="${WHATSAPP_GROUP_JID:-}"
LIMIT="${WHATSAPP_LIMIT:-100}"
TIMEFRAME="${WHATSAPP_TIMEFRAME:-}"

ensure_cli() {
  if ! command -v whatsapp >/dev/null 2>&1; then
    echo "Erreur : la commande 'whatsapp' (eddmann/whatsapp-cli) n'est pas installée." >&2
    echo "Installez-la avec :" >&2
    echo "  curl -fsSL https://raw.githubusercontent.com/eddmann/whatsapp-cli/main/install.sh | sh" >&2
    echo "Ou relancez : $0 --install" >&2
    exit 1
  fi
}

case "${1:-}" in
  --install)
    echo "Installation de eddmann/whatsapp-cli..."
    curl -fsSL https://raw.githubusercontent.com/eddmann/whatsapp-cli/main/install.sh | sh
    echo "Installation terminée. Étape suivante : $0 --login"
    exit 0
    ;;
  --login)
    ensure_cli
    echo "Scannez le QR code ci-dessous avec WhatsApp (Paramètres > Appareils connectés) :"
    whatsapp auth login
    echo ""
    echo "=== Liste de vos groupes WhatsApp ==="
    whatsapp chats --groups
    echo ""
    echo "Copiez l'ID (JID, ex. 120363...@g.us) du groupe \"maison\" dans .env :"
    echo "  echo 'WHATSAPP_GROUP_JID=\"VOTRE_JID\"' > .env"
    exit 0
    ;;
  --groups)
    ensure_cli
    whatsapp sync
    whatsapp chats --groups
    exit 0
    ;;
  -h|--help)
    sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  "")
    ;;
  *)
    GROUP_JID="$1"
    ;;
esac

ensure_cli

if [[ -z "${GROUP_JID}" ]]; then
  echo "Aucun WHATSAPP_GROUP_JID configuré."
  echo "Synchronisation et affichage des groupes pour que vous puissiez confirmer le JID de \"maison\" :"
  whatsapp sync
  whatsapp chats --groups
  echo ""
  echo "Relancez ensuite avec : WHATSAPP_GROUP_JID=\"<JID>\" $0"
  exit 2
fi

mkdir -p "${INBOX_DIR}" "${MEDIA_DIR}"

TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
OUT_JSON="${INBOX_DIR}/messages-${TIMESTAMP}.json"

echo "1/3 Synchronisation WhatsApp..."
whatsapp sync

echo "2/3 Export des messages du groupe ${GROUP_JID}..."
ARGS=("${GROUP_JID}" "--limit" "${LIMIT}" "--format" "json")
if [[ -n "${TIMEFRAME}" ]]; then
  ARGS+=("--timeframe" "${TIMEFRAME}")
fi
whatsapp messages "${ARGS[@]}" > "${OUT_JSON}"
echo "    -> ${OUT_JSON}"

echo "3/3 Téléchargement et déchiffrement des images vers ${MEDIA_DIR}..."
python3 "${SCRIPT_DIR}/download_media.py" --chat "${GROUP_JID}" --out "${MEDIA_DIR}" --limit "${LIMIT}"

echo "Terminé ! Les données brutes sont dans ${INBOX_DIR} (ignoré par Git)."
