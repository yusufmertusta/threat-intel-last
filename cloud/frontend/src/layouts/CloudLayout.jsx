import React, { useState } from 'react';
import { Layout, Menu, Avatar, Dropdown, Typography } from 'antd';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import {
    DashboardOutlined,
    UnorderedListOutlined,
    UserOutlined,
    LogoutOutlined,
    WarningOutlined,
    CloudServerOutlined,
    SafetyCertificateOutlined,
    SettingOutlined,
} from '@ant-design/icons';
import CloudDashboard from '../pages/Cloud/Dashboard';
import CloudIOCList from '../pages/Cloud/IOCList';
import CloudCustomLists from '../pages/Cloud/CustomLists';
import CloudAdminPanel from '../pages/Cloud/AdminPanel';
import Settings from '../pages/Cloud/Settings';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const CloudLayout = () => {
    const navigate = useNavigate();
    const location = useLocation();
    const { logout } = useAuth();
    const { effectiveTheme, isDark } = useTheme();
    const [collapsed, setCollapsed] = useState(false);

    const menuItems = [
        {
            key: '/cloud/dashboard',
            icon: <DashboardOutlined />,
            label: 'Dashboard',
        },
        {
            key: '/cloud/ioc-list',
            icon: <SafetyCertificateOutlined />,
            label: 'IOC List',
        },
        {
            key: '/cloud/custom-lists',
            icon: <UnorderedListOutlined />,
            label: 'Custom Lists',
        },
        {
            key: '/cloud/false-positives',
            icon: <WarningOutlined />,
            label: 'False Positives',
        },
        {
            key: '/cloud/settings',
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
    const textPrimary = isDark ? '#e6edf3' : '#1a0a0a';
    const textSecondary = isDark ? '#fecaca' : '#4a3535';
    const avatarBg = isDark ? '#1a0e0e' : '#fff5f5';
    const avatarBorder = isDark ? 'rgba(220, 38, 38, 0.3)' : 'rgba(220, 38, 38, 0.4)';
    const avatarColor = isDark ? '#fecaca' : '#dc2626';
    const collapseExpandedBg = isDark ? '#1f1616' : '#fff5f5';
    const collapseExpandedHover = isDark ? '#2a1a1a' : '#ffebeb';
    const collapseExpandedColor = isDark ? '#fca5a5' : '#dc2626';
    const logoFilter = isDark
        ? 'drop-shadow(0 0 5px rgba(220, 38, 38, 0.5))'
        : 'drop-shadow(0 0 1px #dc2626) drop-shadow(0 0 2px #dc2626) brightness(1.1)';

    return (
        <Layout style={{ minHeight: '100vh' }}>
            <Sider
                collapsible
                collapsed={collapsed}
                onCollapse={setCollapsed}
                width={240}
                collapsedWidth={72}
                className={`sidebar-${effectiveTheme}`}
                style={{
                    position: 'fixed',
                    left: 0,
                    top: 0,
                    bottom: 0,
                    zIndex: 1000,
                    overflow: 'auto',
                }}
                trigger={null}
            >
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
                    <img src="/armadillo-logo.png" alt="Armadillo" style={{ height: 32, width: 'auto', filter: logoFilter }} />
                    {!collapsed && (
                        <Text strong style={{ color: textPrimary, fontSize: 15, fontFamily: "'Orbitron', sans-serif", letterSpacing: '2px' }}>
                            ARMADILLO
                        </Text>
                    )}
                </div>

                <Menu
                    theme={isDark ? "dark" : "light"}
                    mode="inline"
                    selectedKeys={[location.pathname]}
                    items={menuItems}
                    onClick={({ key }) => navigate(key)}
                    className={`sidebar-menu-${effectiveTheme}`}
                    style={{
                        marginTop: 8,
                        border: 'none',
                    }}
                />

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
                        background: collapsed ? 'rgba(254, 226, 226, 0.15)' : collapseExpandedBg,
                        borderRadius: 8,
                        cursor: 'pointer',
                        color: collapsed ? '#fef2f2' : collapseExpandedColor,
                        fontSize: 12,
                        fontWeight: 500,
                        transition: 'all 200ms ease',
                        border: collapsed ? '1px solid rgba(254, 226, 226, 0.2)' : '1px solid transparent',
                    }}
                    onMouseEnter={(e) => {
                        e.currentTarget.style.background = collapsed ? 'rgba(254, 226, 226, 0.25)' : collapseExpandedHover;
                    }}
                    onMouseLeave={(e) => {
                        e.currentTarget.style.background = collapsed ? 'rgba(254, 226, 226, 0.15)' : collapseExpandedBg;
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
                        <Text style={{ fontSize: 16, fontWeight: 600, color: textPrimary }}>
                            Armadillo
                        </Text>
                        <Text style={{ marginLeft: 12, fontSize: 12, color: '#f87171' }}>
                            Cloud Hub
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
                            <Text style={{ fontWeight: 500, color: textPrimary, fontSize: 13 }}>Cloud Admin</Text>
                            <Avatar
                                size={32}
                                icon={<UserOutlined />}
                                style={{
                                    background: avatarBg,
                                    border: `1px solid ${avatarBorder}`,
                                    color: avatarColor,
                                }}
                            />
                        </div>
                    </Dropdown>
                </Header>
                <Content style={{ margin: 24, minHeight: 280 }}>
                    <Routes>
                        <Route path="/" element={<CloudDashboard />} />
                        <Route path="/dashboard" element={<CloudDashboard />} />
                        <Route path="/ioc-list" element={<CloudIOCList />} />
                        <Route path="/custom-lists" element={<CloudCustomLists />} />
                        <Route path="/false-positives" element={<CloudAdminPanel />} />
                        <Route path="/admin" element={<CloudAdminPanel />} />
                        <Route path="/settings" element={<Settings />} />
                    </Routes>
                </Content>
            </Layout>
        </Layout>
    );
};

export default CloudLayout;
