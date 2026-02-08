import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Button, Select, Row, Col, message, Typography, Divider, Radio, Space } from 'antd';
import { SaveOutlined, SunOutlined, MoonOutlined, SyncOutlined } from '@ant-design/icons';
import { OnPremService } from '../../services/api';
import { useTheme } from '../../context/ThemeContext';

const { Option } = Select;

const { Text, Title } = Typography;

const Settings = () => {
    const [form] = Form.useForm();
    const [loading, setLoading] = useState(false);
    const [initialLoading, setInitialLoading] = useState(true);
    const { theme, setTheme, effectiveTheme, isAuto } = useTheme();

    useEffect(() => {
        const fetchSettings = async () => {
            try {
                setInitialLoading(true);
                const settings = await OnPremService.getSettings();
                form.setFieldsValue(settings);
            } catch (error) {
                message.error("Failed to load settings");
            } finally {
                setInitialLoading(false);
            }
        };
        fetchSettings();
    }, [form]);

    const onFinish = async (values) => {
        try {
            setLoading(true);
            await OnPremService.updateSettings(values);
            message.success('Settings saved successfully');
        } catch (error) {
            message.error("Failed to save settings");
        } finally {
            setLoading(false);
        }
    };

    const handleThemeChange = (e) => {
        setTheme(e.target.value);
        message.success(`Theme changed to ${e.target.value === 'light' ? 'Light' : e.target.value === 'dark' ? 'Dark' : 'Auto'} mode`);
    };

    const SectionTitle = ({ children }) => (
        <Title level={5} style={{
            color: 'var(--text-primary)',
            marginBottom: 16,
            paddingBottom: 8,
            borderBottom: '1px solid var(--border-muted)',
        }}>
            {children}
        </Title>
    );

    return (
        <div className="fade-in">
            <Form
                form={form}
                layout="vertical"
                onFinish={onFinish}
                initialValues={{
                    customer_id: 'CUST-001',
                    smtp_port: '587',
                    log_retention_months: 3,
                }}
            >
                <Row gutter={[24, 24]}>
                    {/* Left Column: General & SMTP */}
                    <Col xs={24} lg={12}>

                        <Card loading={initialLoading}>
                            <SectionTitle>General Configuration</SectionTitle>
                            <Form.Item
                                name="customer_id"
                                label={<Text style={{ color: 'var(--text-secondary)' }}>Licence Key</Text>}
                            >
                                <Input disabled style={{ fontFamily: 'monospace' }} />
                            </Form.Item>
                        </Card>

                        <Card style={{ marginTop: 24 }} loading={initialLoading}>
                            <SectionTitle>SMTP Configuration</SectionTitle>
                            <Text style={{ color: 'var(--text-muted)', display: 'block', marginBottom: 16, fontSize: 13 }}>
                                Configure email settings for alert notifications
                            </Text>
                            <Form.Item
                                name="smtp_server"
                                label={<Text style={{ color: 'var(--text-secondary)' }}>SMTP Server</Text>}
                            >
                                <Input placeholder="smtp.example.com" />
                            </Form.Item>
                            <Row gutter={16}>
                                <Col span={8}>
                                    <Form.Item
                                        name="smtp_port"
                                        label={<Text style={{ color: 'var(--text-secondary)' }}>Port</Text>}
                                    >
                                        <Input placeholder="587" />
                                    </Form.Item>
                                </Col>
                                <Col span={16}>
                                    <Form.Item
                                        name="smtp_username"
                                        label={<Text style={{ color: 'var(--text-secondary)' }}>Username</Text>}
                                    >
                                        <Input placeholder="user@example.com" />
                                    </Form.Item>
                                </Col>
                            </Row>
                            <Form.Item
                                name="smtp_password"
                                label={<Text style={{ color: 'var(--text-secondary)' }}>Password</Text>}
                            >
                                <Input.Password placeholder="••••••••" />
                            </Form.Item>
                            <Form.Item
                                name="alert_email"
                                label={<Text style={{ color: 'var(--text-secondary)' }}>Alert Recipient</Text>}
                            >
                                <Input placeholder="admin@company.com" />
                            </Form.Item>
                        </Card>
                    </Col>

                    {/* Right Column: Appearance, Data Management & Save Button */}
                    <Col xs={24} lg={12}>
                        {/* Appearance Settings Card */}
                        <Card style={{ marginBottom: 24 }}>
                            <SectionTitle>Appearance Settings</SectionTitle>
                            <Text style={{ color: 'var(--text-muted)', display: 'block', marginBottom: 16, fontSize: 13 }}>
                                Choose your preferred theme. Auto mode switches based on time of day.
                            </Text>

                            <Radio.Group
                                value={theme}
                                onChange={handleThemeChange}
                                optionType="button"
                                buttonStyle="solid"
                                size="large"
                                style={{ marginBottom: 16 }}
                            >
                                <Radio.Button value="light" style={{ minWidth: 100 }}>
                                    <Space>
                                        <SunOutlined />
                                        <span>Light</span>
                                    </Space>
                                </Radio.Button>
                                <Radio.Button value="dark" style={{ minWidth: 100 }}>
                                    <Space>
                                        <MoonOutlined />
                                        <span>Dark</span>
                                    </Space>
                                </Radio.Button>
                                <Radio.Button value="auto" style={{ minWidth: 120 }}>
                                    <Space>
                                        <SyncOutlined spin={isAuto} />
                                        <span>Auto</span>
                                    </Space>
                                </Radio.Button>
                            </Radio.Group>
                        </Card>

                        <Card loading={initialLoading}>
                            <SectionTitle>Data Retention</SectionTitle>
                            <Text style={{ color: 'var(--text-muted)', display: 'block', marginBottom: 16, fontSize: 13 }}>
                                Configure how long threat logs are retained to manage disk usage
                            </Text>
                            <Form.Item
                                name="log_retention_months"
                                label={<Text style={{ color: 'var(--text-secondary)' }}>Log Retention Period</Text>}
                            >
                                <Select style={{ width: '100%' }}>
                                    <Option value={1}>1 Month</Option>
                                    <Option value={3}>3 Months</Option>
                                    <Option value={12}>1 Year</Option>
                                </Select>
                            </Form.Item>
                        </Card>

                        <div style={{ marginTop: 24, display: 'flex', justifyContent: 'flex-end' }}>
                            <Form.Item style={{ margin: 0 }}>
                                <Button
                                    type="primary"
                                    htmlType="submit"
                                    icon={<SaveOutlined />}
                                    loading={loading}
                                    size="large"
                                >
                                    Save All Settings
                                </Button>
                            </Form.Item>
                        </div>
                    </Col>
                </Row>
            </Form>
        </div>
    );
};

export default Settings;

