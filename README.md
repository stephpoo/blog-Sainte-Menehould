# Journal des travaux — Sainte-Menehould

Blog statique hébergé sur **GitHub Pages** pour suivre les travaux d'un logement à Sainte-Menehould, alimenté à partir d'un groupe WhatsApp (`maison`).

## Structure du projet

- `index.html`, `assets/style.css`, `assets/app.js` : site statique responsive en français.
- `assets/images/` : photos optimisées publiées sur le blog.
- `posts/data-whatsapp-XX.json` : lots d'articles au format JSON.
- `posts/manifest.json` : index généré automatiquement (évite de modifier `index.html`).
- `feed.xml` : flux RSS 2.0 généré automatiquement.
- `scripts/fetch_whatsapp.sh` : collecte les nouveaux messages et images du groupe WhatsApp vers `inbox/`.
- `scripts/update_manifest.py` : met à jour `posts/manifest.json` et `feed.xml`.
- `inbox/` : dossier temporaire local pour les exports bruts WhatsApp (**ignoré par Git**).

## 1. Connexion WhatsApp (première fois)

1. Installer `eddmann/whatsapp-cli` (basé sur `whatsmeow`) :
   ```bash
   ./scripts/fetch_whatsapp.sh --install
   ```
2. Scanner le QR code et afficher la liste des groupes :
   ```bash
   ./scripts/fetch_whatsapp.sh --login
   ```
3. Enregistrer le JID exact du groupe `"maison"` dans `.env` (ignoré par Git) :
   ```bash
   echo 'WHATSAPP_GROUP_JID="120363XXXXXXXXXX@g.us"' > .env
   ```

## 2. Exporter les nouveaux messages

```bash
./scripts/fetch_whatsapp.sh
```

Les messages JSON et images sont enregistrés dans `inbox/`.

## 3. Publier un nouveau lot d'articles

1. Copier les photos optimisées dans `assets/images/`.
2. Créer `posts/data-whatsapp-02.json` (sur le modèle de `posts/data-whatsapp-01.json`).
3. Mettre à jour le manifeste et le flux RSS :
   ```bash
   python3 scripts/update_manifest.py --site-url https://VOTRE-UTILISATEUR.github.io/VOTRE-DEPOT/
   ```
4. Tester en local :
   ```bash
   python3 -m http.server 8000
   ```
   Puis ouvrir `http://localhost:8000`.

## 4. Activer la newsletter (optionnel)

Dans `index.html`, remplacez `VOTRE-IDENTIFIANT` dans l'attribut `action` du formulaire par votre URL **Buttondown** (ou collez le code d'intégration **Brevo**).

## 5. Publication sur GitHub Pages

```bash
git init
git add .
git commit -m "Site initial du journal des travaux"
git branch -M main
git remote add origin https://github.com/VOTRE-UTILISATEUR/VOTRE-DEPOT.git
git push -u origin main
```

Dans GitHub : **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/ (root)`**.
