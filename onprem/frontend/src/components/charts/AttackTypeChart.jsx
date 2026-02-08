import React from 'react';
import { Card } from 'antd';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';

// Muted professional colors
const COLORS = ['#58a6ff', '#3fb950', '#d29922', '#a371f7', '#8b949e', '#56d4dd'];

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
                    {payload[0].name}: <strong>{payload[0].value}</strong>
                </p>
            </div>
        );
    }
    return null;
};

const AttackTypeChart = ({ data = [] }) => {
    const chartData = data.length > 0 ? data : [
        { name: 'WEB', value: 0 },
        { name: 'FIREWALL', value: 0 },
        { name: 'DNS', value: 0 },
    ];

    const total = chartData.reduce((sum, item) => sum + item.value, 0);

    return (
        <Card
            title="Attack Type Distribution"
            className="chart-card fade-in"
            bordered={false}
            style={{ height: '100%' }}
        >
            <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                    <Pie
                        data={chartData}
                        cx="50%"
                        cy="50%"
                        innerRadius={55}
                        outerRadius={85}
                        paddingAngle={2}
                        dataKey="value"
                    >
                        {chartData.map((entry, index) => (
                            <Cell
                                key={`cell-${index}`}
                                fill={COLORS[index % COLORS.length]}
                                stroke="transparent"
                            />
                        ))}
                    </Pie>
                    <Tooltip content={<CustomTooltip />} />
                    <Legend
                        verticalAlign="bottom"
                        height={36}
                        formatter={(value) => (
                            <span style={{ color: '#8b949e', fontSize: 12 }}>{value}</span>
                        )}
                    />
                    {/* Center text */}
                    <text
                        x="50%"
                        y="50%"
                        textAnchor="middle"
                        dominantBaseline="middle"
                    >
                        <tspan
                            x="50%"
                            dy="-8"
                            style={{ fill: 'var(--text-primary)', fontSize: 24, fontWeight: 600 }}
                        >
                            {total}
                        </tspan>
                        <tspan
                            x="50%"
                            dy="20"
                            style={{ fill: '#6e7681', fontSize: 11 }}
                        >
                            Total
                        </tspan>
                    </text>
                </PieChart>
            </ResponsiveContainer>
        </Card>
    );
};

export default AttackTypeChart;
