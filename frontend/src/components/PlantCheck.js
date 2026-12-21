import React from "react";

export async function readPhoto(file) {
  if (!/^image\/(jpeg|png|webp)$/.test(file.type)) throw Error("Use JPEG, PNG or WebP.");
  const photo = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 1440 / Math.max(photo.width, photo.height));
  canvas.width = Math.round(photo.width * scale);
  canvas.height = Math.round(photo.height * scale);
  canvas.getContext("2d").drawImage(photo, 0, 0, canvas.width, canvas.height);
  photo.close();
  return canvas.toDataURL("image/jpeg", 0.9);
}

const crops = ["Apple", "Bell pepper", "Cherry", "Grape", "Maize", "Orange", "Peach", "Potato", "Squash", "Strawberry", "Tomato"];

export function ScanMode({ crop, onChange, busy }) {
  return (
    <div className="mt-4 rounded-2xl bg-secondary/60 p-4 text-sm leading-relaxed">
      <label className="block font-semibold">
        What would you like to check?
        <select data-testid="crop-mode" value={crop} disabled={busy}
          onChange={e => onChange(e.target.value)}
          className="mt-2 block w-full rounded-xl border border-primary/20 bg-background p-3 text-sm text-foreground">
          <option value="">Identify a plant</option>
          <optgroup label="Check a crop leaf for visible symptoms">
            {crops.map(name => <option key={name} value={name}>{name} · Leaf health</option>)}
          </optgroup>
        </select>
      </label>
      <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
        {crop ? "Use a close-up of one leaf in daylight. Choose the crop only if you know it. A photo cannot confirm a disease." :
          "Show one plant clearly. For a health check, choose your crop above. Photos are processed on the FLORAai server."}
      </p>
    </div>
  );
}

export function PlantCheck({ scan }) {
  const a = scan.analysis;
  const title = a.mode === "identify" ? (scan.confidence == null && !a.match ? "Try another view" : "Suggested identification") : scan.status === "Healthy" ? "No obvious damage" :
    a.source === "catalogue" ? "Reference only" : a.condition ? "Possible issue · " + a.condition : "Health inconclusive";
  return (
    <article data-testid="scan-result" aria-live="polite" className="rounded-3xl border border-primary/15 bg-card p-5 sm:p-7 space-y-5">
      <div className="flex items-center gap-4">
        {scan.image_base64 && <img src={scan.image_base64} className="h-20 w-20 rounded-2xl object-cover" alt="Submitted plant" />}
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground">{a.source === "catalogue" ? "Reference photo" : a.source === "Plant.id" ? "Earlier Plant.id estimate" : a.source}</p>
          <h3 className="font-serif text-2xl">{scan.plant_name}</h3>
          {scan.kannada_name && <p lang="kn">{scan.kannada_name}</p>}
          {a.crop && <p className="text-xs text-muted-foreground">Selected crop · {a.crop}</p>}
          {a.user_label && <p className="text-xs text-muted-foreground">Your label · {a.user_label}</p>}
        </div>
      </div>
      <div className="rounded-2xl bg-secondary/60 p-4">
        <h4 className="font-semibold">{title}</h4>
        {a.condition_score != null && <p className="text-xs">Condition model score · {a.condition_score}%</p>}
        <p className="mt-2 text-sm leading-relaxed">{scan.diagnosis}</p>
        {scan.remedies?.length > 0 && <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
          {scan.remedies.map(tip => <li key={tip}>{tip}</li>)}
        </ul>}
      </div>
      {!!a.candidates?.length && <section>
        <h4 className="font-medium">Species suggestions</h4>
        {a.candidates.map(({ name, score }) => <div key={name} className="mt-2 flex justify-between border-b py-2 text-sm">
          <i>{name}</i><span>{(score * 100).toFixed(1)}%</span>
        </div>)}
        <p className="mt-2 text-xs text-muted-foreground">Model scores indicate relative support for each match. Accuracy on your photos may vary.</p>
      </section>}
      {!!a.comparisons?.length && <section>
        <h4 className="text-sm font-medium">Compare colour and shape</h4>
        <div className="mt-3 grid grid-cols-3 gap-3">{a.comparisons.map(p => <figure key={p.stem}>
          <img className="aspect-square w-full rounded-xl object-cover" src={`/plants/${p.stem}.jpg`} alt={p.name} />
          <figcaption className="mt-2 text-xs">{p.name}</figcaption>
        </figure>)}</div>
      </section>}
    </article>
  );
}
