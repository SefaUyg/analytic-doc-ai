"use client";

import type { ChartData } from "@/types";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

const PALETTE = [
  "hsl(217, 91%, 60%)",
  "hsl(142, 76%, 36%)",
  "hsl(38, 92%, 50%)",
  "hsl(291, 64%, 42%)",
  "hsl(0, 72%, 51%)",
  "hsl(199, 89%, 48%)",
  "hsl(25, 95%, 53%)",
];

interface ChartRendererProps {
  chart: ChartData;
}

export function ChartRenderer({ chart }: ChartRendererProps) {
  if (chart.chart_type === "image" && chart.image_base64) {
    return (
      <div className="mt-4 overflow-hidden rounded-xl border border-border">
        <div className="border-b border-border px-4 py-2 text-xs font-medium text-muted-foreground">
          {chart.title}
        </div>
        <img
          src={`data:image/png;base64,${chart.image_base64}`}
          alt={chart.title}
          className="w-full object-contain"
        />
      </div>
    );
  }

  if (!chart.data || chart.data.length === 0) return null;

  const xKey = chart.x_key || Object.keys(chart.data[0])[0];
  const yKey = chart.y_key || Object.keys(chart.data[0]).find((k) => k !== xKey) || "";

  const ChartWrapper = ({ children }: { children: React.ReactNode }) => (
    <div className="mt-4 overflow-hidden rounded-xl border border-border">
      <div className="border-b border-border px-4 py-2.5 text-sm font-semibold text-foreground">
        {chart.title}
      </div>
      <div className="p-4">
        <ResponsiveContainer width="100%" height={300}>
          {children as React.ReactElement}
        </ResponsiveContainer>
      </div>
    </div>
  );

  if (chart.chart_type === "bar") {
    return (
      <ChartWrapper>
        <BarChart data={chart.data} margin={{ top: 5, right: 20, bottom: 20, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis
            dataKey={xKey}
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
            tickLine={false}
          />
          <YAxis tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }} tickLine={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "8px",
              color: "hsl(var(--foreground))",
            }}
          />
          <Legend />
          <Bar dataKey={yKey} fill={PALETTE[0]} radius={[4, 4, 0, 0]} />
        </BarChart>
      </ChartWrapper>
    );
  }

  if (chart.chart_type === "line") {
    return (
      <ChartWrapper>
        <LineChart data={chart.data} margin={{ top: 5, right: 20, bottom: 20, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis
            dataKey={xKey}
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
            tickLine={false}
          />
          <YAxis tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }} tickLine={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "8px",
              color: "hsl(var(--foreground))",
            }}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey={yKey}
            stroke={PALETTE[0]}
            strokeWidth={2}
            dot={{ fill: PALETTE[0], r: 4 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ChartWrapper>
    );
  }

  if (chart.chart_type === "pie") {
    return (
      <ChartWrapper>
        <PieChart>
          <Pie
            data={chart.data}
            dataKey={yKey}
            nameKey={xKey}
            cx="50%"
            cy="50%"
            outerRadius={110}
            label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
            labelLine={false}
          >
            {chart.data.map((_, index) => (
              <Cell key={`cell-${index}`} fill={PALETTE[index % PALETTE.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "8px",
              color: "hsl(var(--foreground))",
            }}
          />
          <Legend />
        </PieChart>
      </ChartWrapper>
    );
  }

  if (chart.chart_type === "scatter") {
    return (
      <ChartWrapper>
        <ScatterChart margin={{ top: 5, right: 20, bottom: 20, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis
            dataKey={xKey}
            name={xKey}
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
            tickLine={false}
          />
          <YAxis
            dataKey={yKey}
            name={yKey}
            tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
            tickLine={false}
          />
          <Tooltip
            cursor={{ strokeDasharray: "3 3" }}
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "8px",
              color: "hsl(var(--foreground))",
            }}
          />
          <Scatter data={chart.data} fill={PALETTE[0]} />
        </ScatterChart>
      </ChartWrapper>
    );
  }

  return null;
}
