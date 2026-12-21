import React, { useEffect, useState } from "react";
import api from "@/lib/api";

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

export function ScanMode({ cloud, onChange, busy }) {
  const [available, setAvailable] = useState(false);
  useEffect(() => {
    api.get("/scanner").then(({ data }) => setAvailable(data.cloud)).catch(() => setAvailable(false));
  }, []);
  return (
    <div className="mt-4 rounded-2xl bg-secondary/60 p-4 text-sm leading-relaxed">
      {available && <label className="flex items-start gap-3 font-semibold">
        <input className="mt-1" type="checkbox" checked={cloud} disabled={busy}
          onChange={e => onChange(e.target.checked)} />
        Send this photo to Plant.id for species and health suggestions
      </label>}
      <p className="text-muted-foreground">{cloud
        ? "One photo may not establish the cause. Check the suggestions before treating a plant."
        : "Local mode compares your photo with 46 reference images. It cannot diagnose disease."}</p>
    </div>
  );
}

export function PlantCheck({ scan }) {
  const a = scan.analysis;
  const title = scan.status === "Healthy" ? "No obvious damage" :
    a.condition ? "Possible issue · " + a.condition : "Health inconclusive";
  return (
    <article data-testid="scan-result" aria-live="polite" className="rounded-3xl border border-primary/15 bg-card p-5 sm:p-7 space-y-5">
      <div className="flex items-center gap-4">
        {scan.image_base64 && <img src={scan.image_base64} className="h-20 w-20 rounded-2xl object-cover" alt="Submitted plant" />}
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground">{a.source === "catalogue" ? "Local comparison" : "Plant.id estimates"}</p>
          <h3 className="font-serif text-2xl">{scan.plant_name}</h3>
          {a.user_label && <p className="text-xs text-muted-foreground">Your label · {a.user_label}</p>}
        </div>
      </div>
      <div className="rounded-2xl bg-secondary/60 p-4">
        <h4 className="font-semibold">{title}</h4>
        {a.condition_score != null && <p className="text-xs">Condition model score · {a.condition_score}%</p>}
        <p className="mt-2 text-sm leading-relaxed">{scan.diagnosis}</p>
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
