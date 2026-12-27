(function () {
  "use strict";

  const MANIFEST_URL = "posts/manifest.json";
  const timelineEl = document.getElementById("articles");
  const countEl = document.getElementById("post-count");
  const updatedEl = document.getElementById("last-updated");

  const lightbox = document.getElementById("lightbox");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCaption = document.getElementById("lightbox-caption");
  const lightboxClose = document.querySelector(".lightbox-close");

  function formatDateFR(dateStr) {
    if (!dateStr) return "Date inconnue";
    const parsed = new Date(dateStr);
    if (Number.isNaN(parsed.getTime())) return dateStr;
    return new Intl.DateTimeFormat("fr-FR", {
      day: "numeric",
      month: "long",
      year: "numeric",
    }).format(parsed);
  }

  function escapeHTML(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderParagraphs(text) {
    const blocks = String(text || "")
      .split(/\n{2,}/)
      .map((b) => b.trim())
      .filter(Boolean);
    if (blocks.length === 0) return "";
    return blocks
      .map((b) => `<p>${escapeHTML(b).replace(/\n/g, "<br />")}</p>`)
      .join("");
  }

  function normalizeImage(img) {
    if (typeof img === "string") {
      return { src: img, caption: "" };
    }
    return {
      src: img && img.src ? img.src : "",
      caption: img && (img.caption || img.alt) ? img.caption || img.alt : "",
    };
  }

  function openLightbox(src, caption) {
    lightboxImg.src = src;
    lightboxImg.alt = caption || "Photo du chantier";
    lightboxCaption.textContent = caption || "";
    lightbox.hidden = false;
  }

  function closeLightbox() {
    lightbox.hidden = true;
    lightboxImg.src = "";
  }

  lightboxClose.addEventListener("click", closeLightbox);
  lightbox.addEventListener("click", (e) => {
    if (e.target === lightbox) closeLightbox();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !lightbox.hidden) closeLightbox();
  });

  function renderPostCard(post) {
    const article = document.createElement("article");
    article.className = "post-card";

    const tags = Array.isArray(post.tags) ? post.tags : [];
    const tagsHTML = tags
      .map((tag) => `<span class="post-tag">${escapeHTML(tag)}</span>`)
      .join("");

    const images = Array.isArray(post.images)
      ? post.images.map(normalizeImage).filter((i) => i.src)
      : [];

    let galleryHTML = "";
    if (images.length > 0) {
      const items = images
        .map(
          (img) => `
          <figure class="photo-item">
            <img
              src="${escapeHTML(img.src)}"
              alt="${escapeHTML(img.caption || post.title || "Photo des travaux")}"
              loading="lazy"
              data-full="${escapeHTML(img.src)}"
              data-caption="${escapeHTML(img.caption)}"
            />
            ${img.caption ? `<figcaption>${escapeHTML(img.caption)}</figcaption>` : ""}
          </figure>`
        )
        .join("");
      galleryHTML = `<div class="photo-grid">${items}</div>`;
    }

    const bodyText = post.text || post.content || post.body || "";

    article.innerHTML = `
      <div class="post-meta">
        <time class="post-date" datetime="${escapeHTML(post.date || "")}">
          ${escapeHTML(formatDateFR(post.date))}
        </time>
        ${tagsHTML}
      </div>
      <h2 class="post-title">${escapeHTML(post.title || "Mise à jour du chantier")}</h2>
      <div class="post-body">${renderParagraphs(bodyText)}</div>
      ${galleryHTML}
    `;

    article.querySelectorAll(".photo-item img").forEach((imgEl) => {
      imgEl.addEventListener("click", () => {
        openLightbox(imgEl.dataset.full, imgEl.dataset.caption);
      });
    });

    return article;
  }

  async function loadBlog() {
    try {
      const manifestRes = await fetch(MANIFEST_URL, { cache: "no-store" });
      if (!manifestRes.ok) {
        throw new Error(`Impossible de charger ${MANIFEST_URL} (${manifestRes.status})`);
      }

      const manifest = await manifestRes.json();
      const files = Array.isArray(manifest.files) ? manifest.files : [];

      if (files.length === 0) {
        timelineEl.innerHTML =
          '<div class="empty-state">Aucun article publié pour le moment.</div>';
        countEl.textContent = "0 article";
        updatedEl.textContent = "En attente du premier lot WhatsApp";
        return;
      }

      const batches = await Promise.all(
        files.map(async (entry) => {
          const path = typeof entry === "string" ? entry : entry.path;
          const url = path.startsWith("posts/") ? path : `posts/${path}`;
          const res = await fetch(url, { cache: "no-store" });
          if (!res.ok) {
            throw new Error(`Impossible de charger ${url} (${res.status})`);
          }
          const data = await res.json();
          if (Array.isArray(data)) return data;
          if (Array.isArray(data.posts)) return data.posts;
          if (data && typeof data === "object" && data.title) return [data];
          return [];
        })
      );

      const posts = batches
        .flat()
        .filter(Boolean)
        .sort((a, b) => new Date(b.date || 0) - new Date(a.date || 0));

      if (posts.length === 0) {
        timelineEl.innerHTML =
          '<div class="empty-state">Aucun article trouvé dans les fichiers JSON.</div>';
        countEl.textContent = "0 article";
        updatedEl.textContent = "—";
        return;
      }

      timelineEl.innerHTML = "";
      const frag = document.createDocumentFragment();
      posts.forEach((post) => frag.appendChild(renderPostCard(post)));
      timelineEl.appendChild(frag);

      countEl.textContent = `${posts.length} ${posts.length > 1 ? "articles" : "article"}`;
      updatedEl.textContent = `Dernière entrée : ${formatDateFR(posts[0].date)}`;
    } catch (err) {
      console.error(err);
      timelineEl.innerHTML = `
        <div class="error-state">
          <strong>Erreur de chargement du journal.</strong><br />
          Vérifiez que le site est servi via HTTP (ex. GitHub Pages ou <code>python3 -m http.server</code>)
          et que <code>posts/manifest.json</code> est présent.
        </div>`;
      countEl.textContent = "Erreur";
    }
  }

  window.handleNewsletterSubmit = function handleNewsletterSubmit(event) {
    const form = event.target;
    const feedback = document.getElementById("notify-feedback");
    if (form.action.includes("VOTRE-IDENTIFIANT")) {
      event.preventDefault();
      feedback.hidden = false;
      feedback.textContent =
        "Formulaire prêt à être branché : remplacez VOTRE-IDENTIFIANT dans index.html par votre URL Buttondown ou Brevo.";
      return false;
    }
    return true;
  };

  loadBlog();
})();
