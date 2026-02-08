import React, { useState } from 'react';
import { Form, Input, Button, Typography, message, Alert } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const { Title, Text } = Typography;

const Login = () => {
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [showIntro, setShowIntro] = useState(true);
    const [fadeOut, setFadeOut] = useState(false); // For smooth fade
    const navigate = useNavigate();
    const location = useLocation();
    const { login } = useAuth();

    const onFinish = async (values) => {
        setLoading(true);
        setError(null);
        try {
            await login(values.username, values.password);
            message.success('Login successful');

            const defaultPath = '/onprem';
            const from = location.state?.from?.pathname || defaultPath;
            navigate(from, { replace: true });
        } catch (err) {
            setError(err.message || 'Login failed. Please check your credentials.');
        } finally {
            setLoading(false);
        }
    };

    // Video End/Skip Handler with smooth fade
    const handleVideoEnd = () => {
        setFadeOut(true);
        setTimeout(() => {
            setShowIntro(false);
        }, 800); // Wait for fade animation
    };

    return (
        <div style={{
            position: 'relative',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            minHeight: '100vh',
            background: 'linear-gradient(135deg, #0a0505 0%, #150a0a 50%, #0a0505 100%)',
            padding: 24,
            overflow: 'hidden'
        }}>
            {/* Background Glow Effects */}
            <div style={{
                position: 'absolute',
                top: '-50%',
                left: '-20%',
                width: '60%',
                height: '100%',
                background: 'radial-gradient(ellipse, rgba(220, 38, 38, 0.1) 0%, transparent 70%)',
                pointerEvents: 'none'
            }} />
            <div style={{
                position: 'absolute',
                bottom: '-30%',
                right: '-10%',
                width: '50%',
                height: '80%',
                background: 'radial-gradient(ellipse, rgba(185, 28, 28, 0.08) 0%, transparent 70%)',
                pointerEvents: 'none'
            }} />

            {/* Intro Video Overlay */}
            {showIntro && (
                <div style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    width: '100%',
                    height: '100%',
                    zIndex: 1000,
                    background: '#000',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    opacity: fadeOut ? 0 : 1,
                    transition: 'opacity 0.8s ease-out'
                }}>
                    <video
                        autoPlay
                        muted
                        playsInline
                        onEnded={handleVideoEnd}
                        style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    >
                        <source src="/intro.mp4" type="video/mp4" />
                        Your browser does not support the video tag.
                    </video>

                    {/* Skip Button */}
                    <Button
                        type="text"
                        onClick={handleVideoEnd}
                        style={{
                            position: 'absolute',
                            top: 20,
                            right: 20,
                            color: 'rgba(255,255,255,0.7)',
                            zIndex: 1001,
                            backgroundColor: 'rgba(0,0,0,0.5)',
                            borderRadius: 20,
                            padding: '4px 16px'
                        }}
                    >
                        Skip Intro
                    </Button>
                </div>
            )}

            {/* Login Container */}
            <div
                style={{
                    width: '100%',
                    maxWidth: 420,
                    opacity: showIntro && !fadeOut ? 0 : 1,
                    transform: showIntro && !fadeOut ? 'translateY(20px)' : 'translateY(0)',
                    transition: 'opacity 1s ease-out 0.3s, transform 1s ease-out 0.3s'
                }}
            >
                {/* Logo Section */}
                <div style={{ textAlign: 'center', marginBottom: 40 }}>
                    <img
                        src="/armadillo-logo.png"
                        alt="Armadillo Logo"
                        style={{
                            width: 'auto',
                            height: 100,
                            maxWidth: 200,
                            objectFit: 'contain',
                            marginBottom: 24,
                            filter: 'drop-shadow(0 4px 20px rgba(220, 38, 38, 0.4))'
                        }}
                    />
                    <Title
                        level={2}
                        style={{
                            color: '#ffffff',
                            marginBottom: 8,
                            fontFamily: "'Orbitron', sans-serif",
                            fontWeight: 700,
                            letterSpacing: 4,
                            textTransform: 'uppercase',
                            textShadow: '0 0 30px rgba(220, 38, 38, 0.5)'
                        }}
                    >
                        Armadillo
                    </Title>
                    <Text style={{
                        color: '#ef4444',
                        fontSize: 14,
                        fontWeight: 500,
                        letterSpacing: 2,
                        textTransform: 'uppercase'
                    }}>
                        Cyber Threat Intelligence
                    </Text>
                </div>

                {/* Login Form Card */}
                <div style={{
                    background: 'rgba(10, 5, 5, 0.9)',
                    backdropFilter: 'blur(20px)',
                    border: '1px solid rgba(220, 38, 38, 0.25)',
                    borderRadius: 16,
                    padding: 32,
                    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.5), 0 0 60px rgba(220, 38, 38, 0.1)'
                }}>
                    {error && (
                        <Alert
                            message={error}
                            type="error"
                            showIcon
                            style={{ marginBottom: 24, borderRadius: 8 }}
                        />
                    )}

                    <Form
                        name="login_form"
                        initialValues={{ remember: true }}
                        onFinish={onFinish}
                        size="large"
                        layout="vertical"
                    >
                        <Form.Item
                            name="username"
                            rules={[{ required: true, message: 'Please enter your username' }]}
                        >
                            <Input
                                className="login-input"
                                prefix={<UserOutlined />}
                                placeholder="Username"
                                style={{
                                    background: 'rgba(255,255,255,0.05)',
                                    border: 'none',
                                    borderRadius: 8,
                                    height: 48
                                }}
                            />
                        </Form.Item>

                        <Form.Item
                            name="password"
                            rules={[{ required: true, message: 'Please enter your password' }]}
                        >
                            <Input.Password
                                className="login-input"
                                prefix={<LockOutlined />}
                                placeholder="Password"
                                style={{
                                    background: 'rgba(255,255,255,0.05)',
                                    border: 'none',
                                    borderRadius: 8,
                                    height: 48
                                }}
                            />
                        </Form.Item>

                        <Form.Item style={{ marginBottom: 0, marginTop: 32 }}>
                            <Button
                                type="primary"
                                htmlType="submit"
                                block
                                loading={loading}
                                style={{
                                    height: 52,
                                    fontWeight: 700,
                                    fontSize: 15,
                                    letterSpacing: 1,
                                    textTransform: 'uppercase',
                                    background: 'linear-gradient(135deg, #dc2626 0%, #991b1b 100%)',
                                    border: 'none',
                                    borderRadius: 8,
                                    boxShadow: '0 4px 20px rgba(220, 38, 38, 0.5)'
                                }}
                            >
                                Sign In
                            </Button>
                        </Form.Item>
                    </Form>

                    <div style={{
                        marginTop: 24,
                        paddingTop: 20,
                        borderTop: '1px solid rgba(220, 38, 38, 0.2)',
                        textAlign: 'center'
                    }}>
                        <Text style={{ color: '#b08080', fontSize: 12 }}>
                            On-Premise Deployment • Secured Connection
                        </Text>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Login;
