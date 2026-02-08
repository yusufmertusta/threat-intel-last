import React from 'react';
import { Card, Radio, Space, Typography, message } from 'antd';
import { SunOutlined, MoonOutlined, SyncOutlined } from '@ant-design/icons';
import { useTheme } from '../../context/ThemeContext';

const { Text, Title } = Typography;

const Settings = () => {
    const { theme, setTheme, effectiveTheme, isAuto } = useTheme();

    return (
        <div className="fade-in">
            <Title level={3} style={{ color: 'var(--text-primary)', marginBottom: 24 }}>Settings</Title>

            {/* Appearance Settings */}
            <Card style={{ marginBottom: 24 }}>
                <div style={{ marginBottom: 8 }}>
                    <Text strong style={{ fontSize: 16, color: 'var(--text-primary)' }}>
                        Appearance
                    </Text>
                </div>
                <Text style={{ color: 'var(--text-muted)', display: 'block', marginBottom: 20, fontSize: 13 }}>
                    Choose your preferred theme. Auto mode switches based on time of day (Light: 07:00-19:00, Dark: 19:00-07:00).
                </Text>

                <Radio.Group
                    value={theme}
                    onChange={(e) => {
                        setTheme(e.target.value);
                        message.success(`Theme changed to ${e.target.value}`);
                    }}
                    optionType="button"
                    buttonStyle="solid"
                    size="large"
                >
                    <Radio.Button value="light">
                        <Space><SunOutlined /><span>Light</span></Space>
                    </Radio.Button>
                    <Radio.Button value="dark">
                        <Space><MoonOutlined /><span>Dark</span></Space>
                    </Radio.Button>
                    <Radio.Button value="auto">
                        <Space><SyncOutlined /><span>Auto</span></Space>
                    </Radio.Button>
                </Radio.Group>

                {isAuto && (
                    <div style={{ marginTop: 16 }}>
                        <Text style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                            Current effective theme: <strong style={{ color: 'var(--text-primary)' }}>{effectiveTheme}</strong>
                        </Text>
                    </div>
                )}
            </Card>
        </div>
    );
};

export default Settings;
