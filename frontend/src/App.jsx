import {
  Activity,
  Ambulance,
  BarChart3,
  Camera,
  Minus,
  Plus,
  RadioTower,
  RotateCcw,
  Timer,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API = import.meta.env.VITE_API_URL || "";
const LANES = ["NORTH", "EAST", "SOUTH", "WEST"];

const densityStyles = {
  Low: "bg-emerald-400/15 text-emerald-200 border-emerald-400/30",
  Medium: "bg-amber-400/15 text-amber-100 border-amber-400/30",
  High: "bg-orange-500/15 text-orange-100 border-orange-400/30",
  Critical: "bg-rose-500/15 text-rose-100 border-rose-400/30",
};

function App() {
  const [state, setState] = useState(null);
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  const loadState = async () => {
    try {
      const res = await fetch(`${API}/api/state`);
      if (!res.ok) throw new Error("Backend unavailable");
      setState(await res.json());
      setError("");
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadState();
    const id = setInterval(loadState, 1000);
    return () => clearInterval(id);
  }, []);

  const totalVehicles = useMemo(
    () => state?.lanes?.reduce((sum, lane) => sum + lane.vehicles, 0) ?? 0,
    [state],
  );

  const action = async (path, body) => {
    const res = await fetch(`${API}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    setState(await res.json());
  };

  const uploadYolo = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setUploading(true);
    const res = await fetch(`${API}/api/yolo/upload`, { method: "POST", body });
    const payload = await res.json();
    setUploading(false);
    if (!res.ok) {
      setError(payload.error || "YOLO processing failed");
      return;
    }
    setState(payload);
  };

  if (!state) {
    return (
      <main className="min-h-screen bg-command p-6 text-slate-100">
        <div className="mx-auto flex max-w-7xl items-center gap-3 rounded border border-cyan/20 bg-panel p-4">
          <RadioTower className="h-5 w-5 text-cyan" />
          {error || "Connecting to UrbanFlow backend..."}
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-command text-slate-100">
      <div className="mx-auto flex max-w-[1500px] flex-col gap-5 p-4 lg:p-6">
        <header className="flex flex-col gap-4 border-b border-white/10 pb-5 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-3 text-cyan">
              <RadioTower className="h-6 w-6" />
              <span className="text-sm font-semibold uppercase tracking-[0.2em]">Smart Traffic Command</span>
            </div>
            <h1 className="mt-2 text-3xl font-semibold text-white lg:text-4xl">UrbanFlow</h1>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
              Adaptive signal timing driven by live lane density, emergency prioritization, and congestion-aware prediction.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => action("/api/mode", { mode: "simulation" })}
              className={`rounded-full border px-4 py-2 text-sm transition ${state.mode === "simulation" ? "border-cyan bg-cyan/15 text-cyan shadow-[0_0_24px_rgba(34,211,238,0.25)]" : "border-white/10 bg-white/5 text-slate-200 hover:border-cyan hover:text-cyan"}`}
            >
              Simulation Mode
            </button>
            <label className="flex cursor-pointer items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-200 transition hover:border-cyan hover:text-cyan">
              <Camera className="h-4 w-4" />
              {uploading ? "Analyzing..." : "YOLO Upload"}
              <input className="hidden" type="file" accept="image/*,video/*" onChange={uploadYolo} />
            </label>
          </div>
        </header>

        {error && <div className="rounded border border-rose-400/30 bg-rose-500/10 p-3 text-sm text-rose-100">{error}</div>}

        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Metric title="Total Vehicles" value={totalVehicles} icon={<Activity />} />
          <Metric title="Active Lane" value={state.activeLane} icon={<RadioTower />} />
          <Metric title="Remaining Time" value={`${state.remainingSeconds}s`} icon={<Timer />} />
          <Metric title="Average Wait" value={`${state.averageWaitingTime}s`} icon={<BarChart3 />} />
        </section>

        <section className="grid gap-5 xl:grid-cols-[1.35fr_0.95fr]">
          <Intersection state={state} onAction={action} />
          <aside className="grid gap-5">
            <DecisionPanel state={state} onAction={action} />
            <LaneControl lanes={state.lanes} onAction={action} />
          </aside>
        </section>

        <section className="grid gap-5 xl:grid-cols-[1fr_0.85fr]">
          <Analytics history={state.history} />
          <EventLog events={state.events} />
        </section>
      </div>
    </main>
  );
}

function Metric({ title, value, icon }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-panel p-5 shadow-glow transition hover:-translate-y-0.5 hover:shadow-[0_20px_60px_-30px_rgba(16,185,129,0.75)]">
      <div className="flex items-center justify-between text-slate-400">
        <span className="text-sm uppercase tracking-[0.15em] text-slate-400">{title}</span>
        <span className="text-cyan [&>svg]:h-5 [&>svg]:w-5">{icon}</span>
      </div>
      <div className="mt-3 text-3xl font-semibold text-white">{value}</div>
    </div>
  );
}

function Intersection({ state, onAction }) {
  const laneMap = Object.fromEntries(state.lanes.map((lane) => [lane.lane_id, lane]));
  return (
    <div className="rounded border border-white/10 bg-panel p-4 shadow-glow">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">Live Intersection</h2>
        <span className="rounded border border-white/10 bg-white/5 px-3 py-1 text-sm text-slate-300">{state.phase}</span>
      </div>
      <div className="traffic-grid relative mx-auto aspect-square max-h-[720px] min-h-[360px] overflow-hidden rounded bg-road">
        {LANES.map((lane) => (
          <LaneVehicles key={lane} lane={lane} data={laneMap[lane]} signal={state.signals[lane]} />
        ))}
        <div className="absolute left-[34%] top-[34%] h-[32%] w-[32%] border border-white/10 bg-[#172131]" />
        {LANES.map((lane) => (
          <SignalLight key={lane} lane={lane} signal={state.signals[lane]} />
        ))}
        <div className="absolute inset-x-4 bottom-4 flex flex-wrap justify-center gap-2">
          {LANES.map((lane) => (
            <button
              key={lane}
              onClick={() => onAction(`/api/emergency/${lane}`)}
              className="flex items-center gap-2 rounded-full border border-rose-400/30 bg-rose-500/15 px-4 py-2 text-xs font-semibold text-rose-100 transition hover:bg-rose-500/30 hover:scale-[1.02]"
            >
              <Ambulance className="h-4 w-4" />
              {lane}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function LaneVehicles({ lane, data, signal }) {
  const count = Math.min(data?.vehicles ?? 0, 18);
  const isVertical = lane === "NORTH" || lane === "SOUTH";
  const base =
    lane === "NORTH"
      ? "left-[44%] top-2 flex-col"
      : lane === "SOUTH"
        ? "left-[54%] bottom-2 flex-col-reverse"
        : lane === "EAST"
          ? "right-2 top-[44%] flex-row-reverse"
          : "left-2 top-[54%] flex-row";

  return (
    <div className={`absolute flex gap-1 ${base}`}>
      {Array.from({ length: count }).map((_, index) => (
        <span
          key={index}
          className={`vehicle block rounded-sm ${isVertical ? "h-5 w-3" : "h-3 w-5"} ${
            signal === "green" ? "bg-cyan" : signal === "yellow" ? "bg-amber" : "bg-slate-400"
          }`}
          style={{ animationDelay: `${index * 90}ms` }}
        />
      ))}
    </div>
  );
}

function SignalLight({ lane, signal }) {
  const position =
    lane === "NORTH"
      ? "left-[41%] top-[28%]"
      : lane === "SOUTH"
        ? "right-[41%] bottom-[28%]"
        : lane === "EAST"
          ? "right-[28%] top-[41%]"
          : "left-[28%] bottom-[41%]";
  const colors = ["red", "yellow", "green"];
  return (
    <div className={`absolute ${position} flex gap-1 rounded bg-black/60 p-1`}>
      {colors.map((color) => (
        <span
          key={color}
          className={`h-3 w-3 rounded-full ${
            signal === color
              ? color === "green"
                ? "bg-emerald-400 shadow-[0_0_16px_#34d399]"
                : color === "yellow"
                  ? "bg-amber-300 shadow-[0_0_16px_#fcd34d]"
                  : "bg-rose-500 shadow-[0_0_16px_#fb7185]"
              : "bg-slate-700"
          }`}
        />
      ))}
    </div>
  );
}

function DecisionPanel({ state, onAction }) {
  return (
    <div className="rounded border border-white/10 bg-panel p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">AI Decision Engine</h2>
        <button
          onClick={() => onAction("/api/emergency/clear")}
          className="flex items-center gap-2 rounded border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200"
        >
          <RotateCcw className="h-4 w-4" />
          Clear
        </button>
      </div>
      <p className="mt-3 text-sm leading-6 text-slate-300">{state.decision.reason}</p>
      <div className="mt-4 grid grid-cols-2 gap-3">
        <Metric title="Green Time" value={`${state.decision.greenSeconds}s`} icon={<Timer />} />
        <Metric title="Density Class" value={state.decision.category} icon={<Activity />} />
      </div>
    </div>
  );
}

function LaneControl({ lanes, onAction }) {
  return (
    <div className="rounded border border-white/10 bg-panel p-4">
      <h2 className="text-lg font-semibold text-white">Lane Control</h2>
      <div className="mt-4 grid gap-3">
        {lanes.map((lane) => (
          <div key={lane.lane_id} className="rounded border border-white/10 bg-white/[0.03] p-3">
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="font-semibold text-white">{lane.lane_id}</div>
                <div className="text-sm text-slate-400">{lane.vehicles} vehicles</div>
              </div>
              <span className={`rounded border px-2 py-1 text-xs ${densityStyles[lane.category]}`}>
                {lane.category}
              </span>
            </div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={() => onAction(`/api/vehicles/${lane.lane_id}/remove`, { amount: 1 })}
                className="flex h-9 w-9 items-center justify-center rounded border border-white/10 bg-white/5"
                title="Remove vehicle"
              >
                <Minus className="h-4 w-4" />
              </button>
              <button
                onClick={() => onAction(`/api/vehicles/${lane.lane_id}/add`, { amount: 1 })}
                className="flex h-9 w-9 items-center justify-center rounded border border-cyan/30 bg-cyan/10 text-cyan"
                title="Add vehicle"
              >
                <Plus className="h-4 w-4" />
              </button>
              <div className="h-9 flex-1 overflow-hidden rounded bg-slate-800">
                <div className="h-full bg-cyan/70" style={{ width: `${lane.density_percent}%` }} />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Analytics({ history }) {
  return (
    <div className="rounded border border-white/10 bg-panel p-4">
      <h2 className="text-lg font-semibold text-white">Historical Traffic Analytics</h2>
      <div className="mt-4 h-72">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={history}>
            <defs>
              <linearGradient id="trafficFill" x1="0" x2="0" y1="0" y2="1">
                <stop offset="5%" stopColor="#3dd6d0" stopOpacity={0.5} />
                <stop offset="95%" stopColor="#3dd6d0" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="rgba(255,255,255,0.08)" />
            <XAxis dataKey="activeLane" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip contentStyle={{ background: "#0d1b2e", border: "1px solid rgba(255,255,255,0.12)" }} />
            <Area type="monotone" dataKey="totalVehicles" stroke="#3dd6d0" fill="url(#trafficFill)" />
            <Area type="monotone" dataKey="averageDensity" stroke="#f8c14a" fill="transparent" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function EventLog({ events }) {
  return (
    <div className="rounded border border-white/10 bg-panel p-4">
      <h2 className="text-lg font-semibold text-white">Real-Time Event Log</h2>
      <div className="mt-4 max-h-72 space-y-3 overflow-auto pr-1">
        {events.map((event) => (
          <div key={event.id} className="rounded border border-white/10 bg-white/[0.03] p-3">
            <div className="text-xs text-slate-500">{new Date(event.timestamp).toLocaleTimeString()}</div>
            <div className="mt-1 text-sm text-slate-200">{event.message}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;
