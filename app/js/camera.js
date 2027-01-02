// Accès à la caméra du téléphone. Chaque échec est traduit en message clair, avec ce qu'il faut faire.

export class ErreurCamera extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

export function cameraPossible() {
  return !!(globalThis.navigator && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
}

function traduire(e) {
  const nom = e && e.name;
  if (nom === 'NotAllowedError' || nom === 'SecurityError') {
    return new ErreurCamera('refus', 'Accès à la caméra refusé. Autorise la caméra pour ce site dans les réglages du navigateur, puis réessaie.');
  }
  if (nom === 'NotFoundError' || nom === 'OverconstrainedError') {
    return new ErreurCamera('absente', 'Aucune caméra trouvée sur cet appareil. Ouvre l\'appli sur ton téléphone, ou essaie sans caméra.');
  }
  if (nom === 'NotReadableError' || nom === 'AbortError') {
    return new ErreurCamera('occupee', 'La caméra est utilisée par une autre application. Ferme-la, puis réessaie.');
  }
  // Le détail technique (souvent en anglais) part dans le diagnostic, pas dans le message.
  const erreur = new ErreurCamera('inconnue', 'La caméra n\'a pas pu démarrer. Ferme les autres applis qui l\'utilisent, recharge la page, puis réessaie.');
  erreur.detail = [nom, e && e.message].filter(Boolean).join(' : ');
  return erreur;
}

// Ouvre la caméra arrière (ou celle demandée) et la branche sur l'élément vidéo.
export async function ouvrirCamera(video, { deviceId = null } = {}) {
  if (!cameraPossible()) {
    const securise = globalThis.isSecureContext !== false;
    throw new ErreurCamera('indisponible', securise
      ? 'Ce navigateur ne donne pas accès à la caméra en direct. Ouvre l\'appli dans Safari ou Chrome.'
      : 'La caméra en direct exige une adresse en https. Ouvre l\'appli depuis son adresse https.');
  }
  const videoContraintes = {
    width: { ideal: 1920 },
    height: { ideal: 1080 },
    frameRate: { ideal: 30 },
  };
  if (deviceId) videoContraintes.deviceId = { exact: deviceId };
  else videoContraintes.facingMode = { ideal: 'environment' };
  let flux;
  try {
    flux = await navigator.mediaDevices.getUserMedia({ audio: false, video: videoContraintes });
  } catch (e) {
    throw traduire(e);
  }
  video.setAttribute('playsinline', '');
  video.muted = true;
  video.srcObject = flux;
  try {
    await video.play();
  } catch (e) {
    fermerCamera(flux);
    throw traduire(e);
  }
  if (!video.videoWidth) {
    await new Promise((ok) => {
      const fini = () => { video.removeEventListener('loadedmetadata', fini); ok(); };
      video.addEventListener('loadedmetadata', fini);
      setTimeout(fini, 3000);
    });
  }
  return flux;
}

export function fermerCamera(flux) {
  if (!flux) return;
  for (const piste of flux.getTracks()) piste.stop();
}

export async function listerCameras() {
  if (!cameraPossible() || !navigator.mediaDevices.enumerateDevices) return [];
  try {
    const appareils = await navigator.mediaDevices.enumerateDevices();
    return appareils.filter((a) => a.kind === 'videoinput').map((a, i) => ({ id: a.deviceId, nom: a.label || `Caméra ${i + 1}` }));
  } catch {
    return [];
  }
}

// Plage de zoom offerte par la caméra, ou null si le navigateur ne la donne pas.
export function plageZoom(flux) {
  const piste = flux && flux.getVideoTracks()[0];
  if (!piste || !piste.getCapabilities) return null;
  try {
    const z = piste.getCapabilities().zoom;
    if (!z || !(z.max > z.min)) return null;
    const actuel = piste.getSettings && piste.getSettings().zoom;
    return { min: z.min, max: z.max, pas: z.step || 0.1, actuel: actuel || z.min };
  } catch {
    return null;
  }
}

export async function reglerZoom(flux, valeur) {
  const piste = flux && flux.getVideoTracks()[0];
  if (!piste || !piste.applyConstraints) return false;
  try {
    await piste.applyConstraints({ advanced: [{ zoom: valeur }] });
    return true;
  } catch {
    return false;
  }
}

export function infosFlux(flux) {
  const piste = flux && flux.getVideoTracks()[0];
  if (!piste) return {};
  const reglages = piste.getSettings ? piste.getSettings() : {};
  return { nom: piste.label || '', largeur: reglages.width, hauteur: reglages.height, cadence: reglages.frameRate, orientation: reglages.facingMode || '' };
}
