import React from 'react';
import { Card } from 'antd';
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Tooltip, Cell } from 'recharts';

const COLORS = ['#58a6ff', '#3fb950', '#d29922', '#a371f7', '#db6d28'];

const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
        return (
            <div style={{
                background: 'var(--bg-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 6,
                padding: '8px 12px',
            }}>
                <p style={{ color: 'var(--text-primary)', margin: 0, fontSize: 13 }}>
                    {payload[0].payload.name}: <strong>{payload[0].value}</strong>
                </p>
            </div>
        );
    }
    return null;
};

const CountryChart = ({ data = [] }) => {
    // Sort by value and take top 5
    const chartData = data.length > 0
        ? [...data].sort((a, b) => b.value - a.value).slice(0, 5)
        : [
            { name: 'Unknown', value: 0 },
        ];

    return (
        <Card
            title="Top Source Countries"
            className="chart-card fade-in"
            bordered={false}
            style={{ height: '100%' }}
        >
            <ResponsiveContainer width="100%" height={280}>
                <BarChart
                    data={chartData}
                    layout="vertical"
                    margin={{ top: 5, right: 30, left: 0, bottom: 5 }}
                >
                    <XAxis
                        type="number"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6e7681', fontSize: 11 }}
                    />
                    <YAxis
                        type="category"
                        dataKey="name"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#8b949e', fontSize: 12 }}
                        width={80}
                    />
                    <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                    <Bar
                        dataKey="value"
                        radius={[0, 4, 4, 0]}
                        barSize={20}
                    >
                        {chartData.map((entry, index) => (
                            <Cell
                                key={`cell-${index}`}
                                fill={COLORS[index % COLORS.length]}
                            />
                        ))}
                    </Bar>
                </BarChart>
            </ResponsiveContainer>
        </Card>
    );
};

export default CountryChart;
