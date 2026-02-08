import React, { useState, useEffect } from 'react';
import { Form, Input, Button, Typography, message, Alert } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const { Title, Text } = Typography;

const Login = () => {
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    // Animasyon kontrolü için yeni state
    const [isAppReady, setIsAppReady] = useState(false);

    // Video state'leri şimdilik pasif (Video comment out edildiği için kullanılmıyor ama kodda durabilir)
    // const [showIntro, setShowIntro] = useState(true);
    // const [fadeOut, setFadeOut] = useState(false);

    const navigate = useNavigate();
    const location = useLocation();
    const { login } = useAuth();

    // Açılış animasyonu tetikleyicisi
    useEffect(() => {
        // Sayfa yüklendikten 1.5 saniye sonra login formunu aç ve logoyu küçült
        const timer = setTimeout(() => {
            setIsAppReady(true);
        }, 1500);

        return () => clearTimeout(timer);
    }, []);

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

    // Video handler (Şimdilik pasif)
    /*
    const handleVideoEnd = () => {
        setFadeOut(true);
        setTimeout(() => {
            setShowIntro(false);
        }, 800);
    };
    */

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

            {/* Intro Video Overlay - COMMENTED OUT */}
            {/* {showIntro && (
                <div style={{
                    position: 'absolute', top: 0, left: 0, width: '100%', height: '100%',
                    zIndex: 1000, background: '#000', display: 'flex',
                    alignItems: 'center', justifyContent: 'center',
                    opacity: fadeOut ? 0 : 1, transition: 'opacity 0.8s ease-out'
                }}>
                    <video autoPlay muted playsInline onEnded={handleVideoEnd} style={{ width: '100%', height: '100%', objectFit: 'cover' }}>
                        <source src="/intro.mp4" type="video/mp4" />
                    </video>
                    <Button type="text" onClick={handleVideoEnd} style={{
                        position: 'absolute', top: 20, right: 20, color: 'rgba(255,255,255,0.7)',
                        zIndex: 1001, backgroundColor: 'rgba(0,0,0,0.5)', borderRadius: 20, padding: '4px 16px'
                    }}>Skip Intro</Button>
                </div>
            )} 
            */}

            {/* Main Content Container */}
            <div
                style={{
                    width: '100%',
                    maxWidth: 420,
                    // Flex column yapısı elemanları alt alta dizecek
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    // App hazır olana kadar geçiş efekti veriyoruz
                    transition: 'all 1s cubic-bezier(0.4, 0, 0.2, 1)'
                }}
            >
                {/* Logo Section */}
                {/* Logo başlıkta büyük başlayacak, form açılınca küçülecek */}
                <div style={{
                    textAlign: 'center',
                    marginBottom: isAppReady ? 40 : 0, // Form açıldığında margin ekle
                    transform: isAppReady ? 'scale(1)' : 'scale(2.2)', // Başlangıçta 2.2 kat büyük
                    transition: 'all 1.2s cubic-bezier(0.34, 1.56, 0.64, 1)', // Bouncy bir efekt için
                    zIndex: 10
                }}>
                    <img
                        src="/armadillo-logo.png"
                        alt="Armadillo Logo"
                        style={{
                            width: 'auto',
                            height: 100,
                            maxWidth: 200,
                            objectFit: 'contain',
                            marginBottom: 12,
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
                {/* Başlangıçta görünmez ve yüksekliği 0. Logo yukarı itilecek. */}
                <div style={{
                    background: 'rgba(10, 5, 5, 0.9)',
                    backdropFilter: 'blur(20px)',
                    border: '1px solid rgba(220, 38, 38, 0.25)',
                    borderRadius: 16,
                    padding: 32,
                    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.5), 0 0 60px rgba(220, 38, 38, 0.1)',
                    width: '100%',

                    // Animasyon Özellikleri
                    opacity: isAppReady ? 1 : 0,
                    maxHeight: isAppReady ? '800px' : '0px', // Yükseklik animasyonu
                    overflow: 'hidden', // Kapalıyken içeriğin taşmaması için
                    transform: isAppReady ? 'translateY(0)' : 'translateY(40px)', // Hafif yukarı kayma efekti
                    transition: 'all 1s cubic-bezier(0.4, 0, 0.2, 1)',
                    transitionDelay: '0.2s' // Logo hareket etmeye başladıktan çok az sonra başlasın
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