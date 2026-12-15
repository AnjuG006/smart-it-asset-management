"use client";

import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { money } from "@/lib/format";
import { Empty } from "./ui";

/** Horizontal bar chart: long category names stay readable on small screens. */
export default function BarList({ title, data, dataKey, isMoney = false }) {
  const rows = data.map((d) => ({ ...d, [dataKey]: Number(d[dataKey]) }));
  const format = (value) => (isMoney ? money(value) : value);
  return (
    <section className="card">
      <h2>{title}</h2>
      {rows.length === 0 ? (
        <Empty>No data yet.</Empty>
      ) : (
        <ResponsiveContainer width="100%" height={rows.length * 36 + 20}>
          <BarChart data={rows} layout="vertical" margin={{ right: isMoney ? 70 : 30 }}>
            <CartesianGrid horizontal={false} stroke="#eef0f4" />
            <XAxis type="number" hide allowDecimals={false} />
            <YAxis type="category" dataKey="label" width={135} tick={{ fontSize: 12 }} axisLine={false} tickLine={false} />
            <Tooltip formatter={(value) => [format(value), isMoney ? "Per month" : "Assets"]} />
            <Bar dataKey={dataKey} fill="#3b5bdb" radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
              <LabelList dataKey={dataKey} position="right" formatter={format} fontSize={12} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
    </section>
  );
}
