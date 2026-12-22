import { ScanMode, readPhoto } from "@/components/PlantCheck";
import React, { useEffect, useState, useRef, useMemo } from "react";
import { Link, useLocation } from "react-router-dom";
import { Shell, PageHeader } from "@/components/Navbar";
import { ScanResult, statusColor } from "@/components/ScanResult";
import { useAuth } from "@/context/AuthContext";
import api, { apiError } from "@/lib/api";
import { INDIAN_SUBCONTINENT_PLANTS } from "@/lib/indianPlants";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  SelectGroup,
  SelectLabel,
} from "@/components/ui/select";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  UploadCloud,
  Loader2,
  ScanLine,
  X,
  History,
  MailWarning,
  Camera,
  Leaf,
  Sparkles,
  Sprout,
  Image as ImageIcon,
  CheckCircle2,
} from "lucide-react";
import { toast } from "sonner";

const QUICK_SAMPLE_PLANTS = [
  { name: "Coconut Palm (Tengina Mara / Nariyal)", label: "Coconut (ತೆಂಗಿನ ಮರ)", url: "/plants/coconut.jpg", category: "Palms" },
  { name: "Rose (Gulabi Gida / Rosa)", label: "Rose (ಗುಲಾಬಿ ಗಿಡ)", url: "/plants/rose.jpg", category: "Flowers" },
  { name: "Bismarck Palm (Silver Fan Palm)", label: "Bismarck Palm (ಬೆಳ್ಳಿ ತಾಳೆ)", url: "/plants/bismarck_palm.jpg", category: "Palms" },
  { name: "Lipstick Palm (Sealing Wax Palm)", label: "Lipstick Palm (ಕೆಂಪು ತಾಳೆ)", url: "/plants/lipstick_palm.jpg", category: "Palms" },
  { name: "Badam Plant (Indian Almond / Badami Gida)", label: "Badam Plant (ಬಾದಾಮಿ ಗಿಡ)", url: "/plants/badam.jpg", category: "Trees" },
  { name: "Tulsi (Holy Basil / Thulasi)", label: "Tulsi (ತುಳಸಿ)", url: "/plants/tulsi.jpg", category: "Medicinal" },
  { name: "Neem Tree (Bevina Mara / Margosa)", label: "Neem Tree (ಬೇವಿನ ಮರ)", url: "/plants/neem.jpg", category: "Medicinal" },
  { name: "Mango Tree (Mavina Mara / Aam)", label: "Mango Tree (ಮಾವಿನ ಮರ)", url: "/plants/mango.jpg", category: "Fruit" },
  { name: "Snake Plant (Haavu Gida / Sansevieria)", label: "Snake Plant (ಹಾವು ಗಿಡ)", url: "/plants/snake_plant.jpg", category: "Indoor" },
  { name: "Rice / Paddy (Bhattada Gadde / Nel)", label: "Paddy (ಭತ್ತದ ಗದ್ದೆ)", url: "/plants/rice.jpg", category: "Staple" },
  { name: "Tomato (Tamota / Tamatar)", label: "Tomato (ಟೊಮೆಟೊ)", url: "/plants/tomato.jpg", category: "Vegetables" },
  { name: "Money Plant (Mani Plant / Pothos)", label: "Money Plant (ಮನಿ ಪ್ಲಾಂಟ್)", url: "/plants/money_plant.jpg", category: "Indoor" },
  { name: "Aloe Vera (Lolesara / Ghritkumari)", label: "Aloe Vera (ಲೋಳೆಸರ)", url: "/plants/aloe_vera.jpg", category: "Medicinal" },
  { name: "Curry Leaf (Karibevu / Kadi Patta)", label: "Curry Leaf (ಕರಿಬೇವು)", url: "/plants/curry_leaf.jpg", category: "Spices" },
];

export default function Dashboard() {
  const { user } = useAuth();
  const location = useLocation();
  const fileRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [cameraOpen, setCameraOpen] = useState(false);
  const [crop, setCrop] = useState("");
  const [image, setImage] = useState(null);
  useEffect(() => setCrop(""), [image]);
  const [custom, setCustom] = useState("");
  const [plant, setPlant] = useState("");
  const [scanning, setScanning] = useState(false);
  const [scanStage, setScanStage] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [recentError, setRecentError] = useState("");
  const [recent, setRecent] = useState([]);

  const plantGroups = useMemo(() => {
    const groups = {};
    INDIAN_SUBCONTINENT_PLANTS.forEach((p) => {
      const cat = p.category || "General Flora";
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(p);
    });
    return groups;
  }, []);

  useEffect(() => {
    if (location.state?.scanImage) {
      setImage(location.state.scanImage);
      setResult(null);
    }
  }, [location.state]);

  const loadRecent = () =>
    api
      .get("/users/me/history")
      .then((r) => { setRecent(r.data.scans.slice(0, 5)); setRecentError(""); })
      .catch((err) => setRecentError(apiError(err)));

  useEffect(() => {
    loadRecent();
  }, []);

  useEffect(() => {
    if (!scanning) {
      setScanStage(0);
      return;
    }
    const interval = setInterval(() => {
      setScanStage((s) => (s + 1) % 3);
    }, 1200);
    return () => clearInterval(interval);
  }, [scanning]);

  const onFile = async (file) => {
    if (!file) return;
    try {
      setImage(await readPhoto(file));
      setResult(null); setPlant("");
      setError("");
    } catch {
      setError("Choose a readable JPEG, PNG or WebP photo.");
    }
  };

  const loadSamplePlant = async (sample) => {
    setError("");
    setPlant(sample.name);
    try {
      const response = await fetch(sample.url);
      const blob = await response.blob();
      const reader = new FileReader();
      reader.onloadend = () => {
        setImage(reader.result);
        setResult(null);
        toast.info(`Loaded photo for ${sample.label}. Reference photo loaded.`);
      };
      reader.readAsDataURL(blob);
    } catch {
      setError("Could not load sample plant photo. Please try uploading an image.");
    }
  };

  const scan = async () => {
    if (!image) {
      setError("Please upload or capture a plant photo to diagnose.");
      return;
    }
    setScanning(true);
    setError("");
    setResult(null);
    try {
      const { data } = await api.post("/scans", {
        image_base64: image, crop,
        plant_name: plant === "Other / Auto-detect" ? "" : plant === "custom" ? custom : plant,
      }, { timeout: 30000 });
      setResult(data.scan);
      toast.success("Report saved to your history.");
      loadRecent();
    } catch (err) {
      setError(apiError(err));
    } finally {
      setScanning(false);
    }
  };

  const reset = () => {
    setImage(null);
    setResult(null);
    setPlant("");
    if (fileRef.current) fileRef.current.value = "";
  };

  const openCamera = async () => {
    setError("");
    setCameraOpen(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
    } catch (e) {
      setCameraOpen(false);
      setError("Could not access camera. Please check browser permissions or upload a file.");
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    setImage(canvas.toDataURL("image/jpeg", 0.9));
    setResult(null);
    setError("");
    stopCamera();
  };

  const scanMessages = [
    "Checking photo quality…",
    "Reviewing the image…",
    "Preparing your report…",
  ];

  return (
    <Shell>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <PageHeader
          eyebrow={`Plant Care Studio • ${user.name.split(" ")[0]}`}
          title="Scan Your Plant"
          description="Photograph one plant in daylight. Use a whole-plant view for identification or a close-up for symptoms."
          action={
            <Button
              asChild
              variant="outline"
              size="sm"
              className="rounded-full border-primary/20 text-xs font-semibold uppercase tracking-wider"
              data-testid="dashboard-history-button"
            >
              <Link to="/history">
                <History className="mr-1.5 h-3.5 w-3.5" /> My Scan History
              </Link>
            </Button>
          }
        />

        {user.email_verified === false && (
          <Alert
            className="mb-6 rounded-2xl border-[hsl(38_78%_54%)]/40 bg-[hsl(38_78%_54%)]/10"
            data-testid="verify-banner"
          >
            <MailWarning className="h-4 w-4 text-[hsl(38_78%_40%)]" />
            <AlertDescription className="text-xs text-foreground">
              Your email is pending verification.{" "}
              <Link to="/verify-email" className="font-semibold underline underline-offset-2">
                Verify now
              </Link>{" "}
              to enable automated weekly care digests.
            </AlertDescription>
          </Alert>
        )}

        <div className="grid gap-8 lg:grid-cols-[1.3fr_0.9fr] items-start">
          {/* Main Scanner Section */}
          <div className="space-y-6">
            <Card className="rounded-3xl border-primary/20 bg-card shadow-sm overflow-hidden">
              <CardContent className="p-6 sm:p-8">
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => onFile(e.target.files?.[0])}
                  data-testid="plant-upload-input"
                />

                {!image ? (
                  <div className="space-y-4">
                    <button
                      type="button"
                      onClick={() => fileRef.current?.click()}
                      onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                      onDragLeave={() => setIsDragging(false)}
                      onDrop={(e) => {
                        e.preventDefault();
                        setIsDragging(false);
                        if (e.dataTransfer.files?.[0]) onFile(e.dataTransfer.files[0]);
                      }}
                      className={`group flex w-full flex-col items-center justify-center gap-3.5 rounded-2xl border-2 border-dashed py-14 px-6 text-center transition-all ${
                        isDragging
                          ? "border-accent bg-accent/10 scale-[1.01]"
                          : "border-primary/20 bg-secondary/20 hover:border-primary/40 hover:bg-secondary/40"
                      }`}
                      data-testid="upload-dropzone"
                    >
                      <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl border border-primary/20 bg-background/90 text-primary shadow-xs transition-transform duration-300 group-hover:scale-105">
                        <UploadCloud className="h-8 w-8" />
                        <span className="absolute -top-1 -right-1 h-3 w-3 rounded-full bg-accent" />
                      </div>
                      <div>
                        <p className="font-serif text-lg font-medium text-foreground">
                          Upload your plant photo
                        </p>
                        <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
                          Drop photo here or tap to browse · JPG, PNG, WEBP
                        </p>
                      </div>
                    </button>

                    <div className="flex flex-col sm:flex-row items-center gap-3">
                      <Button
                        type="button"
                        variant="outline"
                        onClick={openCamera}
                        className="w-full sm:flex-1 rounded-full border-primary/20 text-xs font-semibold uppercase tracking-wider hover:bg-secondary"
                        data-testid="open-camera-button"
                      >
                        <Camera className="mr-2 h-4 w-4 text-primary" /> Take a Photo with Camera
                      </Button>
                    </div>

                    {/* Quick test sample photos */}
                    <div className="pt-3 border-t border-primary/10">
                      <div className="flex items-center justify-between mb-2">
                        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground font-semibold">
                          Try with sample plant photos:
                        </p>
                        <span className="font-mono text-[9px] text-muted-foreground">14 verified presets</span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {QUICK_SAMPLE_PLANTS.map((sp) => (
                          <button
                            key={sp.label}
                            type="button"
                            onClick={() => loadSamplePlant(sp)}
                            className="inline-flex items-center gap-1.5 rounded-full border border-primary/15 bg-background px-3 py-1 text-[11px] font-medium text-foreground/80 hover:border-accent hover:bg-accent/10 hover:text-foreground transition-all shadow-2xs"
                          >
                            <ImageIcon className="h-3 w-3 text-primary" />
                            <span>{sp.label}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* Image Preview with Viewfinder Brackets & Laser Scanning Beam */}
                    <div className="relative overflow-hidden rounded-2xl bg-neutral-900 shadow-md">
                      <img
                        src={image}
                        alt="Selected plant"
                        className="max-h-96 w-full object-cover"
                        data-testid="preview-image"
                      />

                      {/* Laser scanner overlay during diagnostic run */}
                      {scanning ? (
                        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-black/50 backdrop-blur-2xs">
                          <div className="absolute inset-x-0 h-1 bg-gradient-to-r from-transparent via-accent to-transparent shadow-[0_0_15px_hsl(var(--accent))] animate-scan-laser" />
                          <div className="mx-4 rounded-2xl border border-accent/40 bg-background/90 px-5 py-3 text-center shadow-lg backdrop-blur-md">
                            <div className="flex items-center justify-center gap-2 text-accent font-mono text-xs uppercase tracking-wider font-semibold">
                              <Sparkles className="h-4 w-4 animate-spin" />
                              <span>{crop ? "Checking leaf symptoms" : "Identifying plant"}</span>
                            </div>
                            <p className="mt-1 font-mono text-[11px] text-muted-foreground transition-all">
                              {scanMessages[scanStage]}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <>
                          {/* Reticle Brackets */}
                          <div className="absolute inset-5 pointer-events-none border border-white/20 rounded-xl">
                            <div className="absolute -top-1 -left-1 h-3 w-3 border-t-2 border-l-2 border-accent" />
                            <div className="absolute -top-1 -right-1 h-3 w-3 border-t-2 border-r-2 border-accent" />
                            <div className="absolute -bottom-1 -left-1 h-3 w-3 border-b-2 border-l-2 border-accent" />
                            <div className="absolute -bottom-1 -right-1 h-3 w-3 border-b-2 border-r-2 border-accent" />
                          </div>

                          <button
                            onClick={reset}
                            className="absolute right-3 top-3 flex h-8 w-8 items-center justify-center rounded-full bg-black/70 text-white backdrop-blur-md hover:bg-black transition-colors"
                            data-testid="clear-image-button"
                            disabled={scanning} title="Remove photo"
                          >
                            <X className="h-4 w-4" />
                          </button>

                          <div className="absolute bottom-3 left-3 flex items-center gap-1.5 rounded-full bg-black/60 backdrop-blur-md px-3 py-1 font-mono text-[10px] text-white">
                            <CheckCircle2 className="h-3 w-3 text-accent" />
                            <span>PHOTO READY TO CHECK</span>
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                )}

                {image && <ScanMode crop={crop} onChange={value => { setCrop(value); setResult(null); }} busy={scanning} />}
                <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                  <Select disabled={scanning} value={plant} onValueChange={setPlant}>
                    <SelectTrigger className="sm:w-64 rounded-xl" data-testid="dashboard-spice-select">
                      <SelectValue placeholder="Optional label" />
                    </SelectTrigger>
                    <SelectContent className="max-h-80">
                      <SelectItem value="Other / Auto-detect">No label</SelectItem>
                      <SelectItem value="custom">Enter another plant name</SelectItem>
                      {Object.entries(plantGroups).map(([groupName, items]) => (
                        <SelectGroup key={groupName}>
                          <SelectLabel className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                            {groupName}
                          </SelectLabel>
                          {items.map((p) => (
                            <SelectItem key={p.scientific_name} value={p.name}>
                              {p.kannada_name ? `${p.kannada_name} · ${p.name}` : p.name}
                            </SelectItem>
                          ))}
                        </SelectGroup>
                      ))}
                    </SelectContent>
                  </Select>

                  <Button
                    onClick={scan}
                    disabled={scanning || !image}
                    className="flex-1 rounded-full bg-primary px-6 py-2.5 text-xs font-semibold uppercase tracking-wider text-primary-foreground shadow-sm hover:opacity-95 transition-opacity"
                    data-testid="scan-button"
                  >
                    {scanning ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin text-accent" />
                        Reviewing photo…
                      </>
                    ) : (
                      <>
                        <ScanLine className="mr-2 h-4 w-4" />
                        {crop ? "Check leaf health" : "Identify plant"}
                      </>
                    )}
                  </Button>
                </div>

                {error && (
                  <Alert variant="destructive" className="mt-4 rounded-2xl" data-testid="scan-error">
                    <AlertDescription className="text-xs">{error}</AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>

            {/* Diagnostic Result Certificate */}
            {result && <ScanResult scan={result} />}

            {/* Camera Dialog with Viewfinder */}
            <Dialog open={cameraOpen} onOpenChange={(o) => !o && stopCamera()}>
              <DialogContent className="max-w-md w-[92vw] sm:w-full rounded-3xl p-5 sm:p-6" data-testid="camera-dialog">
                <DialogHeader>
                  <DialogTitle className="font-serif text-lg sm:text-xl">Take Plant Photo</DialogTitle>
                  <DialogDescription className="text-xs">
                    Point your camera at the sick leaf or stem, then tap Take Photo.
                  </DialogDescription>
                </DialogHeader>
                <div className="relative overflow-hidden rounded-2xl bg-black aspect-4/3 sm:aspect-auto sm:h-72">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="h-full w-full object-cover"
                  />
                  {/* Visual reticle */}
                  <div className="absolute inset-4 sm:inset-6 pointer-events-none border border-white/30 rounded-xl">
                    <div className="absolute -top-1 -left-1 h-3 w-3 border-t-2 border-l-2 border-accent" />
                    <div className="absolute -top-1 -right-1 h-3 w-3 border-t-2 border-r-2 border-accent" />
                    <div className="absolute -bottom-1 -left-1 h-3 w-3 border-b-2 border-l-2 border-accent" />
                    <div className="absolute -bottom-1 -right-1 h-3 w-3 border-b-2 border-r-2 border-accent" />
                  </div>
                </div>
                <div className="flex gap-3 mt-4">
                  <Button
                    variant="outline"
                    className="flex-1 rounded-full text-xs font-semibold uppercase"
                    onClick={stopCamera}
                    data-testid="camera-cancel-button"
                  >
                    Cancel
                  </Button>
                  <Button
                    className="flex-1 rounded-full bg-primary text-primary-foreground text-xs font-semibold uppercase"
                    onClick={capturePhoto}
                    data-testid="camera-capture-button"
                  >
                    <Camera className="mr-1.5 h-3.5 w-3.5" /> Take Photo
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>

          {/* Right Column: Recent Scans & Photo Tips */}
          <div className="space-y-6">
            <div>
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-serif text-lg font-medium text-foreground">
                  Recent Scans
                </h3>
                <Link
                  to="/history"
                  className="font-mono text-[10px] uppercase tracking-wider text-primary hover:underline"
                >
                  View all ({recent.length})
                </Link>
              </div>

              <div className="space-y-2.5" data-testid="recent-scans">
                {recentError ? <button className="text-sm" onClick={loadRecent}>History unavailable. Retry</button> : recent.length === 0 ? (
                  <Card className="rounded-2xl border-dashed border-primary/20 bg-transparent">
                    <CardContent className="flex flex-col items-center gap-2 py-10 text-center">
                      <Sprout className="h-8 w-8 text-muted-foreground/40" />
                      <p className="text-xs text-muted-foreground">
                        No scans yet. Upload or take a plant photo above.
                      </p>
                    </CardContent>
                  </Card>
                ) : (
                  recent.map((s) => (
                    <Link
                      key={s.id}
                      to={`/history?scan=${s.id}`}
                      className="block group"
                      data-testid={`recent-scan-${s.id}`}
                    >
                      <Card className="rounded-2xl border-primary/10 bg-card p-3.5 transition-all hover:border-primary/30 hover:shadow-xs">
                        <div className="flex items-center justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate font-serif text-sm font-medium text-foreground group-hover:text-primary transition-colors">
                              {s.plant_name || "Plant"}
                            </p>
                            <p className="font-mono text-[10px] text-muted-foreground mt-0.5">
                              {new Date(s.created_at).toLocaleDateString()} · {s.health_score == null ? (s.analysis?.mode === "identify" ? "Identification" : s.status === "Unknown" ? "Inconclusive" : s.status) : s.health_score + "/100"}
                            </p>
                          </div>
                          <Badge
                            className={`rounded-full border text-[10px] font-mono uppercase tracking-wider ${statusColor(
                              s.status
                            )}`}
                          >
                            {s.status}
                          </Badge>
                        </div>
                      </Card>
                    </Link>
                  ))
                )}
              </div>
            </div>

            {/* Photo Guide Tips */}
            <div className="rounded-3xl border border-primary/15 bg-secondary/30 p-6">
              <div className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.2em] text-primary font-semibold">
                <Leaf className="h-3.5 w-3.5 text-accent" />
                <span>Tips for Taking Good Photos</span>
              </div>
              <h4 className="mt-2 font-serif text-base font-medium text-foreground">
                How to get the most accurate results
              </h4>
              <ul className="mt-3 space-y-2 text-xs text-muted-foreground leading-relaxed">
                <li className="flex items-start gap-2">
                  <span className="text-accent font-bold">›</span>
                  <span><strong>Good Daylight:</strong> Take photos in bright morning or diffused daylight so leaves are clearly visible.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-accent font-bold">›</span>
                  <span><strong>Focus on the Spots:</strong> Make sure the camera clearly captures the diseased spots along with some healthy leaf.</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-accent font-bold">›</span>
                  <span><strong>Check Under the Leaf:</strong> Turn the leaf over if tiny pests, webs, or white powder are hiding underneath.</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </Shell>
  );
}
