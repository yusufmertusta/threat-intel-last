import React, { useState } from 'react';
import { Layout, Menu, Avatar, Dropdown, Typography } from 'antd';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import {
    DashboardOutlined,
    UnorderedListOutlined,
    SettingOutlined,
    UserOutlined,
    LogoutOutlined,
    FileTextOutlined,
    SafetyCertificateOutlined,
} from '@ant-design/icons';
import OnPremDashboard from '../pages/OnPrem/Dashboard';
import OnPremThreatLogs from '../pages/OnPrem/ThreatLogs';
import OnPremCustomLists from '../pages/OnPrem/CustomLists';
import OnPremSettings from '../pages/OnPrem/Settings';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const OnPremLayout = () => {
    const navigate = useNavigate();
    const location = useLocation();
    const { logout } = useAuth();
    const { effectiveTheme, isDark } = useTheme();
    const [collapsed, setCollapsed] = useState(false);

    const menuItems = [
        {
            key: '/onprem/dashboard',
            icon: <DashboardOutlined />,
            label: 'Dashboard',
        },
        {
            key: '/onprem/threat-logs',
            icon: <FileTextOutlined />,
            label: 'Threat Logs',
        },
        {
            key: '/onprem/custom-lists',
            icon: <UnorderedListOutlined />,
            label: 'Custom Lists',
        },
        {
            key: '/onprem/settings',
            icon: <SettingOutlined />,
            label: 'Settings',
        },
    ];

    const userMenuItems = [
        {
            key: 'logout',
            icon: <LogoutOutlined />,
            label: 'Logout',
            onClick: () => {
                logout();
                navigate('/login');
            },
        },
    ];

    // Theme-aware colors
    const themeColors = {
        // Header text colors
        headerTitle: isDark ? '#e6edf3' : '#1a0a0a',
        headerBadge: '#f87171', // Red stays same for brand
        headerAdmin: isDark ? '#ffffff' : '#1a0a0a',

        // Avatar colors
        avatarBg: isDark ? '#1a0e0e' : '#fef2f2',
        avatarBorder: 'rgba(220, 38, 38, 0.3)',
        avatarIcon: isDark ? '#fecaca' : '#dc2626',

        // Sidebar logo text
        sidebarLogoText: isDark ? '#ffffff' : '#1a0a0a',

        // Collapse button
        collapseBg: isDark
            ? (collapsed ? 'rgba(254, 226, 226, 0.15)' : '#1f1616')
            : (collapsed ? 'rgba(220, 38, 38, 0.1)' : '#f0e0e0'),
        collapseBgHover: isDark
            ? (collapsed ? 'rgba(254, 226, 226, 0.25)' : '#2a1a1a')
            : (collapsed ? 'rgba(220, 38, 38, 0.2)' : '#e8d5d5'),
        collapseText: isDark
            ? (collapsed ? '#fef2f2' : '#fca5a5')
            : (collapsed ? '#dc2626' : '#991b1b'),
        collapseBorder: isDark
            ? (collapsed ? '1px solid rgba(254, 226, 226, 0.2)' : '1px solid transparent')
            : (collapsed ? '1px solid rgba(220, 38, 38, 0.3)' : '1px solid rgba(220, 38, 38, 0.2)'),
    };

    return (
        <Layout style={{ minHeight: '100vh' }}>
            <Sider
                collapsible
                collapsed={collapsed}
                onCollapse={setCollapsed}
                width={240}
                collapsedWidth={72}
                style={{
                    position: 'fixed',
                    left: 0,
                    top: 0,
                    bottom: 0,
                    zIndex: 1000,
                    overflow: 'auto',
                }}
                trigger={null}
                className={`sidebar-${effectiveTheme}`}
            >
                {/* Logo Area */}
                <div
                    style={{
                        height: 64,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: collapsed ? 'center' : 'flex-start',
                        padding: collapsed ? '0' : '0 20px',
                        borderBottom: collapsed ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid rgba(220, 38, 38, 0.35)',
                        gap: 10,
                        transition: 'all 200ms ease',
                    }}
                >
                    <img
                        src="/armadillo-logo.png"
                        alt="Armadillo"
                        style={{
                            width: 32,
                            height: 32,
                            filter: isDark
                                ? (collapsed
                                    ? 'drop-shadow(0 0 12px rgba(254, 202, 202, 0.6)) brightness(1.2)'
                                    : 'drop-shadow(0 0 8px rgba(220, 38, 38, 0.5))')
                                : (collapsed
                                    ? 'drop-shadow(0 0 1px #dc2626) drop-shadow(0 0 2px #dc2626) drop-shadow(0 0 8px rgba(220, 38, 38, 0.8)) brightness(1.1)'
                                    : 'drop-shadow(0 0 1px #dc2626) drop-shadow(0 0 2px #dc2626) drop-shadow(0 0 6px rgba(220, 38, 38, 0.6)) brightness(1.1)'),
                            transition: 'filter 200ms ease',
                        }}
                    />
                    {!collapsed && (
                        <Text strong style={{
                            color: themeColors.sidebarLogoText,
                            fontSize: 15,
                            fontFamily: "'Orbitron', sans-serif",
                            letterSpacing: 2,
                            textTransform: 'uppercase'
                        }}>
                            Armadillo
                        </Text>
                    )}
                </div>

                {/* Navigation Menu */}
                <Menu
                    theme={isDark ? "dark" : "light"}
                    mode="inline"
                    selectedKeys={[location.pathname]}
                    items={menuItems}
                    onClick={({ key }) => navigate(key)}
                    style={{
                        marginTop: 8,
                        border: 'none',
                    }}
                    className={`sidebar-menu-${effectiveTheme}`}
                />

                {/* Collapse Toggle */}
                <div
                    onClick={() => setCollapsed(!collapsed)}
                    style={{
                        position: 'absolute',
                        bottom: 16,
                        left: '50%',
                        transform: 'translateX(-50%)',
                        width: collapsed ? 40 : 'calc(100% - 24px)',
                        height: 36,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        background: themeColors.collapseBg,
                        borderRadius: 8,
                        cursor: 'pointer',
                        color: themeColors.collapseText,
                        fontSize: 12,
                        fontWeight: 500,
                        transition: 'all 200ms ease',
                        border: themeColors.collapseBorder,
                    }}
                    onMouseEnter={(e) => {
                        e.currentTarget.style.background = themeColors.collapseBgHover;
                    }}
                    onMouseLeave={(e) => {
                        e.currentTarget.style.background = themeColors.collapseBg;
                    }}
                >
                    {collapsed ? '»' : '« Collapse'}
                </div>
            </Sider>

            <Layout style={{ marginLeft: collapsed ? 72 : 240, transition: 'margin-left 200ms ease' }}>
                <Header
                    style={{
                        padding: '0 24px',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        height: 64,
                        position: 'sticky',
                        top: 0,
                        zIndex: 999,
                    }}
                >
                    <div>
                        <Text style={{ fontSize: 16, fontWeight: 600, color: themeColors.headerTitle }}>
                            Armadillo
                        </Text>
                        <Text style={{ marginLeft: 12, fontSize: 12, color: themeColors.headerBadge, fontWeight: 500 }}>
                            On-Prem
                        </Text>
                    </div>
                    <Dropdown menu={{ items: userMenuItems }} placement="bottomRight" trigger={['click']}>
                        <div style={{
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: 10,
                            padding: '6px 12px',
                            borderRadius: 8,
                            transition: 'background 150ms ease',
                        }}>
                            <Text style={{ fontWeight: 500, color: themeColors.headerAdmin, fontSize: 13 }}>Admin</Text>
                            <Avatar
                                size={32}
                                icon={<UserOutlined />}
                                style={{
                                    background: themeColors.avatarBg,
                                    border: `1px solid ${themeColors.avatarBorder}`,
                                    color: themeColors.avatarIcon,
                                }}
                            />
                        </div>
                    </Dropdown>
                </Header>
                <Content style={{ margin: 24, minHeight: 280 }}>
                    <Routes>
                        <Route path="/" element={<OnPremDashboard />} />
                        <Route path="/dashboard" element={<OnPremDashboard />} />
                        <Route path="/threat-logs" element={<OnPremThreatLogs />} />
                        <Route path="/custom-lists" element={<OnPremCustomLists />} />
                        <Route path="/settings" element={<OnPremSettings />} />
                    </Routes>
                </Content>
            </Layout>
        </Layout>
    );
};

export default OnPremLayout;

