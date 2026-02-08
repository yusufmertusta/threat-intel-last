import React from 'react';
import { Card, Statistic } from 'antd';
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';

const StatCard = ({ title, value, prefix, suffix, icon, trend, trendValue, color = '#58a6ff' }) => {
    return (
        <Card
            className="stat-card fade-in"
            bordered={false}
            style={{
                height: '100%',
            }}
        >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ flex: 1 }}>
                    <Statistic
                        title={title}
                        value={value}
                        prefix={prefix}
                        suffix={suffix}
                        valueStyle={{
                            color: 'var(--text-primary)',
                            fontWeight: 600,
                            fontSize: 28,
                        }}
                    />
                    {trend && (
                        <div style={{
                            marginTop: 8,
                            fontSize: 12,
                            color: trend === 'up' ? '#3fb950' : '#f85149',
                            display: 'flex',
                            alignItems: 'center',
                            gap: 4,
                        }}>
                            {trend === 'up' ? <ArrowUpOutlined /> : <ArrowDownOutlined />}
                            <span>{trendValue}</span>
                        </div>
                    )}
                </div>
                {icon && (
                    <div
                        style={{
                            width: 48,
                            height: 48,
                            borderRadius: 8,
                            background: 'rgba(88, 166, 255, 0.1)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            fontSize: 22,
                            color: color,
                        }}
                    >
                        {icon}
                    </div>
                )}
            </div>
        </Card>
    );
};

export default StatCard;
