import React, { useState, useEffect } from 'react';
import { Card, Table, Tag, Space, Select, Button, message, Input, Popconfirm, Tooltip } from 'antd';
import { ReloadOutlined, DownloadOutlined, SearchOutlined, DeleteOutlined } from '@ant-design/icons';
import { CloudService } from '../../services/api';
import dayjs from 'dayjs';

const IOCList = () => {
    const [loading, setLoading] = useState(false);
    const [iocs, setIocs] = useState([]);
    const [total, setTotal] = useState(0);
    const [pagination, setPagination] = useState({ current: 1, pageSize: 50 });
    const [filters, setFilters] = useState({
        ioc_type: null,
        min_reputation: null,
        search: '',
        source_filter: null  // "osint_only" | "onprem_only" | null (all)
    });

    const fetchIOCs = async (page = 1, pageSize = 50) => {
        try {
            setLoading(true);
            // Backend uses 'skip' for offset, not 'page'
            const skip = (page - 1) * pageSize;
            const params = {
                skip: skip,
                limit: pageSize,
            };

            // Add filters only if they have values
            if (filters.search) params.search = filters.search;
            if (filters.ioc_type) params.ioc_type = filters.ioc_type;
            if (filters.min_reputation !== null && filters.min_reputation !== undefined) {
                params.min_reputation = filters.min_reputation;
            }
            if (filters.source_filter) params.source_filter = filters.source_filter;

            const data = await CloudService.getIOCs(params);
            setIocs(data.iocs || []);
            setTotal(data.total || 0);
            setPagination({ current: page, pageSize });
        } catch (error) {
            console.error('Failed to fetch IOCs:', error);
            message.error('Failed to load IOCs');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchIOCs();
    }, []);

    const handleTableChange = (paginationConfig) => {
        fetchIOCs(paginationConfig.current, paginationConfig.pageSize);
    };

    const handleFilterChange = (key, value) => {
        setFilters(prev => ({ ...prev, [key]: value }));
    };

    const handleSearch = () => {
        fetchIOCs(1, pagination.pageSize);
    };

    const handleReset = () => {
        setFilters({ ioc_type: null, min_reputation: null, search: '', source_filter: null });
        setTimeout(() => fetchIOCs(1, pagination.pageSize), 100);
    };

    const handleExport = async (format) => {
        try {
            message.loading({ content: `Exporting to ${format.toUpperCase()}...`, key: 'export' });

            const params = {};
            if (filters.search) params.search = filters.search;
            if (filters.ioc_type) params.ioc_type = filters.ioc_type;
            if (filters.min_reputation !== null) params.min_reputation = filters.min_reputation;

            if (format === 'csv') {
                await CloudService.exportIOCsCSV(params);
            } else if (format === 'json') {
                await CloudService.exportIOCsJSON(params);
            }

            message.success({ content: `Exported to ${format.toUpperCase()} successfully`, key: 'export' });
        } catch (error) {
            console.error('Export failed:', error);
            message.error({ content: 'Export failed', key: 'export' });
        }
    };

    const handleDelete = async (iocId) => {
        try {
            await CloudService.deleteIOC(iocId);
            message.success('IOC deleted successfully');
            fetchIOCs(pagination.current, pagination.pageSize);
        } catch (error) {
            console.error('Failed to delete IOC:', error);
            message.error('Failed to delete IOC');
        }
    };

    const copyToClipboard = async (text, label = 'Text') => {
        try {
            // Try modern API first
            await navigator.clipboard.writeText(text);
            message.success(`${label} copied`);
        } catch (err) {
            // Fallback for HTTP / non-secure contexts
            try {
                const textArea = document.createElement("textarea");
                textArea.value = text;

                // Avoid scrolling to bottom
                textArea.style.top = "0";
                textArea.style.left = "0";
                textArea.style.position = "fixed";
                textArea.style.opacity = "0";
                textArea.style.pointerEvents = "none";

                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();

                const successful = document.execCommand('copy');
                document.body.removeChild(textArea);

                if (successful) {
                    message.success(`${label} copied`);
                } else {
                    throw new Error('Fallback failed');
                }
            } catch (fallbackErr) {
                console.error('Copy failed:', fallbackErr);
                message.error('Failed to copy due to browser security restrictions');
            }
        }
    };

    const columns = [
        {
            title: 'IOC Value',
            dataIndex: 'ioc_value',
            key: 'ioc_value',
            width: 200,
            render: (text) => (
                <Tooltip title="Click to copy">
                    <span
                        style={{ cursor: 'pointer' }}
                        onClick={() => copyToClipboard(text, 'IOC Value')}
                    >
                        {text}
                    </span>
                </Tooltip>
            )
        },
        {
            title: 'Type',
            dataIndex: 'ioc_type',
            key: 'ioc_type',
            width: 100,
            render: (type) => {
                const color = type === 'ip' ? 'blue' : type === 'domain' ? 'green' : 'orange';
                return <Tag color={color}>{type?.toUpperCase()}</Tag>;
            }
        },
        {
            title: 'Reputation Score',
            dataIndex: 'reputation_score',
            key: 'reputation_score',
            width: 150,
            render: (score) => {
                const isHighRisk = score >= 80;
                const color = isHighRisk ? 'red' : score >= 50 ? 'orange' : 'green';
                return (
                    <Tag
                        color={color}
                        style={isHighRisk ? { fontWeight: 'bold', fontSize: '14px' } : {}}
                    >
                        {score}
                    </Tag>
                );
            }
        },
        {
            title: 'First Seen',
            dataIndex: 'first_seen',
            key: 'first_seen',
            width: 180,
            render: (text) => dayjs(text).tz().format('YYYY-MM-DD HH:mm')
        },
        {
            title: 'Last Seen',
            dataIndex: 'last_seen',
            key: 'last_seen',
            width: 180,
            render: (text) => dayjs(text).tz().format('YYYY-MM-DD HH:mm')
        },
        {
            title: 'Sources',
            dataIndex: 'sources',
            key: 'sources',
            width: 200,
            render: (sources) => {
                try {
                    const sourceList = typeof sources === 'string' ? JSON.parse(sources) : sources;
                    if (!Array.isArray(sourceList)) return sources;

                    // Known OSINT sources
                    const osintPatterns = ['USOM', 'AbuseIPDB', 'VirusTotal', 'ThreatFox', 'AlienVault', 'OSINT'];

                    return (
                        <Space wrap size={[4, 4]}>
                            {sourceList.map((src, idx) => {
                                // Handle both string and object formats
                                let srcStr = typeof src === 'object' ? (src.name || JSON.stringify(src)) : String(src);

                                // Classification priority:
                                // 1. Blacklist-* = Red (customer blacklist)
                                // 2. ThreatLog-* = Orange (active threat detection)
                                // 3. OSINT patterns = Blue
                                // 4. Other = Cyan

                                const isBlacklist = srcStr.startsWith('Blacklist-');
                                const isThreatLog = srcStr.startsWith('ThreatLog-');
                                const isOsint = osintPatterns.some(pattern =>
                                    srcStr.toLowerCase().includes(pattern.toLowerCase())
                                );

                                let color = 'cyan';
                                let displayName = srcStr;
                                let fullText = srcStr;
                                let isCopyable = false;

                                if (isBlacklist) {
                                    color = 'red';
                                    const licenseKey = srcStr.replace('Blacklist-', '');
                                    fullText = licenseKey; // Tooltip shows full key
                                    // Truncate for display if long (UUID length is 36)
                                    if (licenseKey.length > 13) {
                                        displayName = `🛡️ ${licenseKey.substring(0, 8)}...${licenseKey.substring(licenseKey.length - 4)}`;
                                    } else {
                                        displayName = `🛡️ ${licenseKey}`;
                                    }
                                    isCopyable = true;
                                } else if (isThreatLog) {
                                    color = 'volcano';
                                    const licenseKey = srcStr.replace('ThreatLog-', '');
                                    fullText = licenseKey; // Tooltip shows full key
                                    // Truncate for display if long
                                    if (licenseKey.length > 13) {
                                        displayName = `⚠️ ${licenseKey.substring(0, 8)}...${licenseKey.substring(licenseKey.length - 4)}`;
                                    } else {
                                        displayName = `⚠️ ${licenseKey}`;
                                    }
                                    isCopyable = true;
                                } else if (isOsint) {
                                    color = 'blue';
                                }

                                const tagContent = (
                                    <Tag
                                        key={idx}
                                        color={color}
                                        style={{ margin: 0 }}
                                    >
                                        {displayName}
                                    </Tag>
                                );

                                if (isCopyable) {
                                    return (
                                        <Tooltip title={fullText} key={idx}>
                                            {tagContent}
                                        </Tooltip>
                                    );
                                }
                                return tagContent;

                            })}
                        </Space>
                    );
                } catch {
                    return sources;
                }
            }
        },
        {
            title: 'Action',
            key: 'action',
            width: 80,
            render: (_, record) => (
                <Popconfirm
                    title="Delete IOC"
                    description="Are you sure you want to delete this IOC?"
                    onConfirm={() => handleDelete(record.id)}
                    okText="Yes"
                    cancelText="No"
                    okButtonProps={{ danger: true }}
                >
                    <Button
                        type="text"
                        danger
                        icon={<DeleteOutlined />}
                    />
                </Popconfirm>
            ),
        }
    ];

    return (
        <div className="fade-in">
            <Card
                title="Aggregated IOC List"
                extra={
                    <Space>
                        <Button icon={<ReloadOutlined />} onClick={() => fetchIOCs(1, pagination.pageSize)}>
                            Refresh
                        </Button>
                        <Button icon={<DownloadOutlined />} onClick={() => handleExport('csv')}>
                            Export CSV
                        </Button>
                        <Button icon={<DownloadOutlined />} onClick={() => handleExport('json')}>
                            Export JSON
                        </Button>
                    </Space>
                }
            >
                {/* Filters */}
                <Space style={{ marginBottom: 16 }} wrap>
                    <Input.Search
                        placeholder="Search IOC value"
                        style={{ width: 250 }}
                        value={filters.search}
                        onChange={(e) => handleFilterChange('search', e.target.value)}
                        onSearch={handleSearch}
                    />

                    <Select
                        placeholder="Filter by Type"
                        style={{ width: 120 }}
                        allowClear
                        value={filters.ioc_type}
                        onChange={(value) => handleFilterChange('ioc_type', value)}
                    >
                        <Select.Option value="ip">IP</Select.Option>
                        <Select.Option value="domain">Domain</Select.Option>
                        <Select.Option value="hash">Hash</Select.Option>
                    </Select>

                    <Select
                        placeholder="Min Reputation"
                        style={{ width: 150 }}
                        allowClear
                        value={filters.min_reputation}
                        onChange={(value) => handleFilterChange('min_reputation', value)}
                    >
                        <Select.Option value={0}>0 (Low)</Select.Option>
                        <Select.Option value={50}>50 (Medium)</Select.Option>
                        <Select.Option value={80}>80 (High)</Select.Option>
                    </Select>

                    <Select
                        placeholder="Source Filter"
                        style={{ width: 160 }}
                        allowClear
                        value={filters.source_filter}
                        onChange={(value) => handleFilterChange('source_filter', value)}
                    >
                        <Select.Option value="osint_only">🔵 OSINT Only</Select.Option>
                        <Select.Option value="onprem_only">🔴 On-Prem Detected</Select.Option>
                    </Select>

                    <Button type="primary" icon={<SearchOutlined />} onClick={handleSearch}>
                        Apply Filters
                    </Button>
                    <Button onClick={handleReset}>
                        Reset
                    </Button>
                </Space>

                <Table
                    columns={columns}
                    dataSource={iocs}
                    rowKey="id"
                    loading={loading}
                    pagination={{
                        ...pagination,
                        total,
                        showSizeChanger: true,
                        showTotal: (total) => `Total ${total} IOCs`,
                    }}
                    onChange={handleTableChange}
                />
            </Card>
        </div>
    );
};

export default IOCList;
