import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Table, Tag, Space, Button, message, List, Typography, Alert } from 'antd';
import {
    CloudServerOutlined,
    GlobalOutlined,
    SafetyCertificateOutlined,
    WarningOutlined,
    ExportOutlined,
    ReloadOutlined,
    ClusterOutlined,
    LinkOutlined,
    FileTextOutlined,
    CopyOutlined
} from '@ant-design/icons';
import StatCard from '../../components/StatCard';
import SeverityChart from '../../components/charts/SeverityChart';
import SourceDistributionChart from '../../components/charts/SourceDistributionChart';
import { CloudService } from '../../services/api';

const { Text } = Typography;

const CloudDashboard = () => {
    const [loading, setLoading] = useState(true);
    const [stats, setStats] = useState({
        total_iocs: 0,
        onprem_instances: 0,
        osint_sources: 0,
        fp_queue: 0,
        total_ip: 0,
        total_domain: 0,
        total_hash: 0
    });
    const [sourceDistributionData, setSourceDistributionData] = useState([]);
    const [severityData, setSeverityData] = useState([]);
    const [osintSources, setOsintSources] = useState([]);
    const [edlStatus, setEdlStatus] = useState([]);
    const [edlError, setEdlError] = useState(null);

    const fetchData = async () => {
        try {
            setLoading(true);
            // Fetch EDLs separately to capture error
            let edlData = [];
            try {
                edlData = await CloudService.getEDLStatus();
                console.log("EDL Data:", edlData);

                if (Array.isArray(edlData) && edlData.length > 0) {
                    setEdlStatus(edlData);
                    setEdlError(null);
                } else {
                    setEdlStatus([]);
                    // DEBUG: Show what we received
                    setEdlError("Debug: Received empty or invalid data: " + JSON.stringify(edlData));
                }
            } catch (err) {
                console.error("EDL Fetch Error", err);
                setEdlError("Fetch Error: " + (err.message || "Unknown"));
                setEdlStatus([]);
            }

            const [statsData, sourceDistribution, severity, sources] = await Promise.all([
                CloudService.getStats().catch(() => ({})),
                CloudService.getChartData('source_distribution').catch(() => []),
                CloudService.getChartData('severity').catch(() => []),
                CloudService.getOSINTSources().catch(() => []),
            ]);

            setStats(statsData || {
                total_iocs: 0,
                onprem_instances: 0,
                osint_sources: 0,
                fp_queue: 0,
                total_ip: 0,
                total_domain: 0,
                total_hash: 0
            });
            setSourceDistributionData(Array.isArray(sourceDistribution) ? sourceDistribution : []);
            setSeverityData(Array.isArray(severity) ? severity : []);
            // Safely handle sources response
            if (Array.isArray(sources)) {
                setOsintSources(sources.map(s => ({ ...s, key: s.id })));
            } else {
                setOsintSources([]);
            }

        } catch (error) {
            console.error("Failed to fetch cloud dashboard data", error);
            message.error("Failed to load dashboard data");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 60000); // Poll every minute
        return () => clearInterval(interval);
    }, []);

    const handleExport = async (format) => {
        try {
            message.loading({ content: `Generating ${format.toUpperCase()} export...`, key: 'export' });

            if (format === 'csv') {
                await CloudService.exportIOCsCSV({});
            } else if (format === 'json') {
                await CloudService.exportIOCsJSON({});
            } else if (format === 'txt') {
                await CloudService.exportIOCsTXT({});
            }

            message.success({ content: `Export complete`, key: 'export' });
        } catch (error) {
            console.error('Export failed:', error);
            message.error({ content: 'Export failed', key: 'export' });
        }
    };

    const copyToClipboard = (text) => {
        navigator.clipboard.writeText(text);
        message.success('EDL URL copied to clipboard');
    };

    const sourceColumns = [
        { title: 'Source Name', dataIndex: 'name', key: 'name' },
        {
            title: 'URL',
            dataIndex: 'url',
            key: 'url',
            render: (url) => <a href={url} target="_blank" rel="noopener noreferrer">{url}</a>
        },
        {
            title: 'Type',
            dataIndex: 'is_paid',
            key: 'is_paid',
            render: (isPaid) => <Tag color={isPaid ? 'gold' : 'blue'}>{isPaid ? 'Paid' : 'Free'}</Tag>
        },
        {
            title: 'Status',
            dataIndex: 'active',
            key: 'active',
            render: (active) => <Tag color={active ? 'success' : 'error'}>{active ? 'Active' : 'Inactive'}</Tag>
        },
        { title: 'Last Update', dataIndex: 'last_updated', key: 'last_updated', render: (d) => new Date(d).toLocaleString() },
    ];

    return (
        <div className="fade-in">
            {/* Stats Row */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} sm={12} md={6}>
                    <StatCard
                        title="Total Aggregated IOCs"
                        value={stats.total_iocs}
                        icon={<SafetyCertificateOutlined />}
                        color="#1890ff"
                    />
                </Col>
                <Col xs={24} sm={12} md={6}>
                    <StatCard
                        title="Connected On-Prem Instances"
                        value={stats.onprem_instances}
                        icon={<CloudServerOutlined />}
                        color="#52c41a"
                    />
                </Col>
                <Col xs={24} sm={12} md={6}>
                    <StatCard
                        title="Active OSINT Sources"
                        value={stats.osint_sources}
                        icon={<GlobalOutlined />}
                        color="#722ed1"
                    />
                </Col>
                <Col xs={24} sm={12} md={6}>
                    <StatCard
                        title="False Positive Queue"
                        value={stats.fp_queue}
                        icon={<WarningOutlined />}
                        color="#faad14"
                        trend={stats.fp_queue > 0 ? "up" : "neutral"}
                        trendValue={stats.fp_queue > 0 ? "Needs Review" : "All Clear"}
                    />
                </Col>
            </Row>

            {/* Type Stats Row */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} md={8}>
                    <StatCard
                        title="Total IPs"
                        value={stats.total_ip}
                        icon={<ClusterOutlined />}
                        color="#13c2c2"
                    />
                </Col>
                <Col xs={24} md={8}>
                    <StatCard
                        title="Total Domains"
                        value={stats.total_domain}
                        icon={<LinkOutlined />}
                        color="#2f54eb"
                    />
                </Col>
                <Col xs={24} md={8}>
                    <StatCard
                        title="Total Hashes"
                        value={stats.total_hash}
                        icon={<FileTextOutlined />}
                        color="#eb2f96"
                    />
                </Col>
            </Row>

            {/* Charts Row */}
            <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} md={12}>
                    <SourceDistributionChart data={sourceDistributionData} />
                </Col>
                <Col xs={24} md={12}>
                    <SeverityChart data={severityData} />
                </Col>
            </Row>

            {/* Intelligence Sources Table */}
            <Card
                title="Threat Intelligence Sources"
                className="fade-in"
                extra={<Button icon={<ReloadOutlined />} onClick={fetchData}>Refresh</Button>}
                style={{ marginBottom: 24 }}
            >
                <Table
                    columns={sourceColumns}
                    dataSource={osintSources}
                    pagination={false}
                    loading={loading}
                />
            </Card>

            {/* Export Actions */}
            <Card title="Export Intelligence" className="fade-in" style={{ marginBottom: 24 }}>
                <Space size="large">

                    <Button icon={<ExportOutlined />} size="large" onClick={() => handleExport('csv')}>
                        Export CSV
                    </Button>
                    <Button icon={<ExportOutlined />} size="large" onClick={() => handleExport('json')}>
                        Export JSON
                    </Button>
                    <Button type="dashed" icon={<ExportOutlined />} size="large" onClick={() => handleExport('txt')}>
                        Export TXT (Firewall Ready)
                    </Button>
                </Space>
            </Card>

            {/* Published EDLs - MOVED TO BOTTOM */}
            <Card title="Published EDLs" style={{ marginBottom: 24 }} className="fade-in">
                {edlError && <Alert message="Error loading EDLs" description={edlError} type="error" showIcon style={{ marginBottom: 16 }} />}

                <Table
                    dataSource={edlStatus}
                    pagination={false}
                    rowKey="token"
                    columns={[
                        {
                            title: 'List Name',
                            dataIndex: 'name',
                            key: 'name',
                            render: (text) => <Text strong>{text}</Text>
                        },
                        {
                            title: 'Type',
                            dataIndex: 'type',
                            key: 'type',
                            render: (type) => <Tag color={type === 'Static' ? 'cyan' : 'purple'}>{type}</Tag>
                        },
                        {
                            title: 'Entries',
                            dataIndex: 'count',
                            key: 'count',
                            render: (count) => <Tag color="blue">{count}</Tag>
                        },
                        {
                            title: 'EDL URL',
                            key: 'url',
                            render: (_, record) => {
                                const url = record.token && record.token.startsWith('http')
                                    ? record.token
                                    : `${window.location.origin}/api/edl/${record.token}`;
                                return (
                                    <a href={url} target="_blank" rel="noopener noreferrer">
                                        <LinkOutlined /> {url}
                                    </a>
                                );
                            }
                        }
                    ]}
                />
            </Card>
        </div>
    );
};

export default CloudDashboard;
