import ADROSONIC_IMAGE from "../../assets/home/adrosonic.jpg";
import INSPACE_IMAGE from "../../assets/home/inspace.jpg";

export const CURRENT_HOME_HIGHLIGHTS = [
  {
    id: "nvidia-coe",
    kind: "technology",
    eyebrow: "AI · HPC · RESEARCH",
    title: "NVIDIA-powered Centre of Excellence",
    summary: "Eight high-performance systems powered by NVIDIA B200 GPUs support advanced AI, data science, robotics, VLSI, drug discovery, precision agriculture and semiconductor research.",
    sourceLabel: "BIT Mesra institutional update · 2026",
  },
  {
    id: "adrosonic-build",
    kind: "event",
    eyebrow: "CURRENT · 03–04 OCT 2026",
    title: "ADROSONIC BUILD",
    summary: "24-Hour Student Hackathon at BIT Mesra.",
    asset: ADROSONIC_IMAGE,
  },
  {
    id: "space-skill-course",
    kind: "event",
    eyebrow: "25–30 OCT 2026",
    title: "Short-Term Skill Development Course",
    summary: "Upcoming programme from Space Engineering and Rocketry.",
    asset: INSPACE_IMAGE,
  },
] as const;

export const UPCOMING_EVENT_HIGHLIGHTS = [
  { date: "03–04 OCT", title: "ADROSONIC BUILD", meta: "24-Hour Student Hackathon" },
  { date: "05–10 OCT", title: "Empowering Hotel Leaders for Global Standards", meta: "Management Studies" },
  { date: "25–30 OCT", title: "Short-Term Skill Development Course", meta: "Space Engineering & Rocketry" },
  { date: "28–29 OCT", title: "VENTUREX", meta: "BIT Mesra" },
  { date: "04 NOV", title: "Celebration Unplugged", meta: "BIT Mesra" },
] as const;
