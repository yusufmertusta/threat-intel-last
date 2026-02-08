import React, { useState } from 'react';
import { Card, Select } from 'antd';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const { Option } = Select;

const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
        return (
            <div style={{
                background: 'var(--bg-elevated)',
                border: '1px solid var(--border-default)',
                borderRadius: 6,
                padding: '8px 12px',
            }}>
                <p style={{ color: 'var(--text-secondary)', margin: 0, fontSize: 11, marginBottom: 4 }}>
                    {label}
                </p>
                <p style={{ color: 'var(--text-primary)', margin: 0, fontSize: 13 }}>
                    Logs: <strong>{payload[0].value}</strong>
                </p>
            </div>
        );
    }
    return null;
};

const LogVolumeChart = ({ data = [] }) => {
    const [period, setPeriod] = useState('daily');

    const defaultData = {
        daily: [
            { name: 'Mon', logs: 0 },
            { name: 'Tue', logs: 0 },
            { name: 'Wed', logs: 0 },
            { name: 'Thu', logs: 0 },
            { name: 'Fri', logs: 0 },
            { name: 'Sat', logs: 0 },
            { name: 'Sun', logs: 0 },
        ],
        weekly: [
            { name: 'Week 1', logs: 0 },
            { name: 'Week 2', logs: 0 },
            { name: 'Week 3', logs: 0 },
            { name: 'Week 4', logs: 0 },
        ],
        monthly: [
            { name: 'Jan', logs: 0 },
            { name: 'Feb', logs: 0 },
            { name: 'Mar', logs: 0 },
            { name: 'Apr', logs: 0 },
            { name: 'May', logs: 0 },
            { name: 'Jun', logs: 0 },
        ],
    };

    const chartData = data.length > 0 ? data : defaultData[period];

    return (
        <Card
            title="Log Volume"
            className="chart-card fade-in"
            bordered={false}
            extra={
                <Select
                    value={period}
                    onChange={setPeriod}
                    style={{ width: 100 }}
                    size="small"
                >
                    <Option value="daily">Daily</Option>
                    <Option value="weekly">Weekly</Option>
                    <Option value="monthly">Monthly</Option>
                </Select>
            }
            style={{ height: '100%' }}
        >
            <ResponsiveContainer width="100%" height={280}>
                <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                    <defs>
                        <linearGradient id="logGradient" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#58a6ff" stopOpacity={0.3} />
                            <stop offset="100%" stopColor="#58a6ff" stopOpacity={0} />
                        </linearGradient>
                    </defs>
                    <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#21262d"
                        vertical={false}
                    />
                    <XAxis
                        dataKey="name"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6e7681', fontSize: 11 }}
                        dy={10}
                    />
                    <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6e7681', fontSize: 11 }}
                        dx={-10}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Area
                        type="monotone"
                        dataKey="logs"
                        stroke="#58a6ff"
                        strokeWidth={2}
                        fill="url(#logGradient)"
                    />
                </AreaChart>
            </ResponsiveContainer>
        </Card>
    );
};

export default LogVolumeChart;
