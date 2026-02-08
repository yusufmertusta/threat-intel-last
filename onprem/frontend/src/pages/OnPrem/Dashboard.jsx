import React, { useEffect, useState } from 'react';
import { Row, Col, Card, Table, Tag, message, Button, Typography } from 'antd';
import {
    FileTextOutlined,
    BugOutlined,
    GlobalOutlined,
    CheckCircleOutlined,
    CloseCircleOutlined,
    CloudSyncOutlined,
    LinkOutlined,
    DatabaseOutlined,
} from '@ant-design/icons';
import StatCard from '../../components/StatCard';
import AlertCard from '../../components/AlertCard';
import SeverityChart from '../../components/charts/SeverityChart';
import AttackTypeChart from '../../components/charts/AttackTypeChart';
import CountryChart from '../../components/charts/CountryChart';
import LogVolumeChart from '../../components/charts/LogVolumeChart';
import { OnPremService } from '../../services/api';
import api from '../../services/api';
import { formatDateToIstanbul, formatDateAsIs } from '../../utils/dateUtils';

const { Text } = Typography;

const OnPremDashboard = () => {
    const [loading, setLoading] = useState(true);
    const [stats, setStats] = useState({
        total_logs: 0,
        logs_24h: 0,
        threats_detected: 0,
        unique_countries: 0,
        last_cloud_sync: null
    });
    const [severityData, setSeverityData] = useState([]);
    const [attackTypeData, setAttackTypeData] = useState([]);
    const [countryData, setCountryData] = useState([]);
    const [logVolumeData, setLogVolumeData] = useState([]);
    const [topAttacks, setTopAttacks] = useState([]);

    const [warnings, setWarnings] = useState([]);
    const [systemStatus, setSystemStatus] = useState(null);
    const [logVolumePeriod, setLogVolumePeriod] = useState('daily');
    const [edlStats, setEdlStats] = useState([]);

    useEffect(() => {
        fetchAllData();
        const interval = setInterval(fetchAllData, 30000);
        return () => clearInterval(interval);
    }, []);

    const fetchAllData = async () => {
        try {
            setLoading(true);
            await Promise.all([
                fetchStats(),
                fetchCharts(),
                fetchWarnings(),
                fetchSystemStatus(),
                fetchEdlStats()
            ]);
        } catch (error) {
            console.error("Failed to fetch dashboard data", error);
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const res = await OnPremService.getStats();
            setStats(res);
        } catch (err) { console.error(err); }
    };

    const fetchCharts = async () => {
        try {
            const [sev, type, country, top] = await Promise.all([
                OnPremService.getChartData('severity'),
                OnPremService.getChartData('attack_type'),
                OnPremService.getChartData('country'),
                OnPremService.getTopAttacks()
            ]);
            setSeverityData(sev);
            setAttackTypeData(type);
            setCountryData(country);
            setTopAttacks(top.map((a, i) => ({ ...a, key: i })));
            // Fetch log volume separately with period
            await fetchLogVolume(logVolumePeriod);
        } catch (err) { console.error(err); }
    };

    const fetchLogVolume = async (period) => {
        try {
            const vol = await OnPremService.getChartData('log_volume', { period });
            setLogVolumeData(vol);
        } catch (err) { console.error(err); }
    };

    const handlePeriodChange = async (period) => {
        setLogVolumePeriod(period);
        await fetchLogVolume(period);
    };

    const fetchEdlStats = async () => {
        try {
            const res = await api.onPrem.get("/dashboard/edl_stats");
            setEdlStats(res.data || []);
        } catch (err) { console.error(err); }
    };

    const fetchWarnings = async () => {
        try {
            const res = await api.onPrem.get("/warnings");
            if (Array.isArray(res.data)) {
                setWarnings(res.data);
            } else {
                setWarnings([]);
            }
        } catch (err) { console.error(err); }
    };

    const fetchSystemStatus = async () => {
        try {
            const res = await api.onPrem.get("/system/status");
            setSystemStatus(res.data);
        } catch (err) { console.error(err); }
    };

    const handleManualSync = async () => {
        try {
            message.loading({ content: 'Syncing with Cloud...', key: 'sync' });
            await OnPremService.triggerSync();
            await fetchSystemStatus();
            message.success({ content: 'Sync completed successfully!', key: 'sync' });
        } catch (error) {
            message.error({ content: 'Sync failed!', key: 'sync' });
        }
    };

    const deviceColumns = [
        {
            title: 'Device IP',
            dataIndex: 'ip',
            key: 'ip',
            render: (text) => <Text style={{ color: 'var(--text-primary)', fontFamily: 'monospace' }}>{text}</Text>
        },
        {
            title: 'Last Seen',
            dataIndex: 'last_seen',
            key: 'last_seen',
            render: (text) => <Text style={{ color: '#8b949e' }}>{new Date(text).toLocaleString()}</Text>
        },
        {
            title: 'Status',
            key: 'status',
            render: (_, record) => {
                const isOnline = (new Date() - new Date(record.last_seen)) < 5 * 60 * 1000;
                return (
                    <Tag
                        color={isOnline ? 'success' : 'error'}
                        icon={isOnline ? <CheckCircleOutlined /> : <CloseCircleOutlined />}
                    >
                        {isOnline ? 'ONLINE' : 'OFFLINE'}
                    </Tag>
                );
            }
        }
    ];

    const attackColumns = [
        {
            title: '#',
            key: 'rank',
            width: 50,
            render: (_, __, index) => <Text style={{ color: '#6e7681' }}>{index + 1}</Text>
        },
        {
            title: 'Attack Name',
            dataIndex: 'name',
            key: 'name',
            render: (text) => <Text style={{ color: 'var(--text-primary)' }}>{text}</Text>
        },
        {
            title: 'Count',
            dataIndex: 'count',
            key: 'count',
            width: 80,
            render: (count) => <Text strong style={{ color: '#58a6ff' }}>{count}</Text>
        },
    ];

    const integrationData = systemStatus?.integration_status
        ? Object.entries(systemStatus.integration_status)
            .map(([ip, time]) => ({ key: ip, ip, last_seen: time }))
            .sort((a, b) => new Date(b.last_seen) - new Date(a.last_seen))
            .slice(0, 4)
        : [];

    return (
        <div className="fade-in">
            {/* Warnings Section */}
            {warnings.length > 0 && (
                <div style={{ marginBottom: 24 }}>
                    {warnings.map((w, idx) => (
                        <AlertCard
                            key={idx}
                            type="error"
                            message="System Warning"
                            description={`${w.message} (${new Date(w.timestamp).toLocaleTimeString()})`}
                            onClose={() => { }}
                        />
                    ))}
                </div>
            )}

            {/* Statistics Cards */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} sm={12} lg={6}>
                    <StatCard
                        title="Total Logs"
                        value={stats.total_logs}
                        icon={<FileTextOutlined />}
                        trend="up"
                        trendValue={`+${stats.logs_24h} (24h)`}
                        color="#58a6ff"
                    />
                </Col>
                <Col xs={24} sm={12} lg={6}>
                    <StatCard
                        title="Threats Detected"
                        value={stats.threats_detected}
                        icon={<BugOutlined />}
                        color="#f85149"
                    />
                </Col>
                <Col xs={24} sm={12} lg={6}>
                    <StatCard
                        title="Unique Countries"
                        value={stats.unique_countries}
                        icon={<GlobalOutlined />}
                        color="#3fb950"
                    />
                </Col>
                <Col xs={24} sm={12} lg={6}>
                    <Card className="stat-card fade-in" bordered={false} style={{ height: '100%' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div style={{ flex: 1 }}>
                                <Text style={{ color: '#8b949e', fontSize: 13, fontWeight: 500 }}>
                                    Cloud Sync
                                </Text>
                                <div style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: 16, marginTop: 8 }}>
                                    {formatDateAsIs(systemStatus?.last_cloud_sync)}
                                </div>
                                <Button
                                    size="small"
                                    icon={<CloudSyncOutlined />}
                                    onClick={handleManualSync}
                                    style={{ marginTop: 12 }}
                                >
                                    Sync Now
                                </Button>
                            </div>
                            <div style={{
                                width: 48,
                                height: 48,
                                borderRadius: 8,
                                background: 'rgba(163, 113, 247, 0.1)',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                fontSize: 22,
                                color: '#a371f7',
                            }}>
                                <CloudSyncOutlined />
                            </div>
                        </div>
                    </Card>
                </Col>
            </Row>

            {/* Charts Row 1 */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} lg={12}>
                    <AttackTypeChart data={attackTypeData} />
                </Col>
                <Col xs={24} lg={12}>
                    <CountryChart data={countryData} />
                </Col>
            </Row>

            {/* Charts Row 2 */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} lg={12}>
                    <SeverityChart data={severityData} />
                </Col>
                <Col xs={24} lg={12}>
                    <LogVolumeChart
                        data={logVolumeData}
                        period={logVolumePeriod}
                        onPeriodChange={handlePeriodChange}
                    />
                </Col>
            </Row>

            {/* Tables Row */}
            <Row gutter={[16, 16]}>
                <Col xs={24} lg={12}>
                    <Card title="Latest Integration Statuses" bordered={false}>
                        <Table
                            columns={deviceColumns}
                            dataSource={integrationData}
                            pagination={false}
                            size="small"
                        />
                    </Card>
                </Col>
                <Col xs={24} lg={12}>
                    <Card title="Top Threat Activities" bordered={false}>
                        <Table
                            columns={attackColumns}
                            dataSource={topAttacks}
                            pagination={false}
                            size="small"
                            loading={loading}
                        />
                    </Card>
                </Col>
            </Row>

            {/* Published EDLs Widget */}
            <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
                <Col xs={24}>
                    <Card
                        title="Published EDLs"
                        bordered={false}
                        className="fade-in"
                    >
                        <Table
                            dataSource={edlStats}
                            pagination={false}
                            rowKey="url"
                            size="small"
                            columns={[
                                {
                                    title: 'List Name',
                                    dataIndex: 'name',
                                    key: 'name',
                                    render: (text) => <Text strong style={{ color: 'var(--text-primary)' }}>{text}</Text>
                                },
                                {
                                    title: 'Type',
                                    dataIndex: 'type',
                                    key: 'type',
                                    render: (type) => (
                                        <Tag color={type === 'Static' ? 'cyan' : 'purple'}>
                                            {type || 'Static'}
                                        </Tag>
                                    )
                                },
                                {
                                    title: 'Entries',
                                    dataIndex: 'count',
                                    key: 'count',
                                    render: (count) => <Tag color="blue">{count}</Tag>
                                },
                                {
                                    title: 'EDL URL',
                                    dataIndex: 'url',
                                    key: 'url',
                                    render: (url) => (
                                        <a href={url} target="_blank" rel="noopener noreferrer" style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#58a6ff' }}>
                                            <LinkOutlined /> {url}
                                        </a>
                                    )
                                }
                            ]}
                        />
                    </Card>
                </Col>
            </Row>
        </div>
    );
};

export default OnPremDashboard;
