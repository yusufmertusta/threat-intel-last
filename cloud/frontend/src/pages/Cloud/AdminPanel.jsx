import React, { useState, useEffect } from 'react';
import dayjs from 'dayjs';
import { Table, Button, Card, Tag, Space, Modal, message, Descriptions, Input, Tooltip } from 'antd';
import { CheckCircleOutlined, CloseCircleOutlined, EyeOutlined, ReloadOutlined } from '@ant-design/icons';
import { CloudService } from '../../services/api';

const CloudAdminPanel = () => {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState([]);
    const [selectedReport, setSelectedReport] = useState(null);
    const [isModalVisible, setIsModalVisible] = useState(false);
    const [adminNotes, setAdminNotes] = useState('');
    const [searchText, setSearchText] = useState('pending'); // Default to pending as it's a queue

    const fetchData = async () => {
        try {
            setLoading(true);
            const response = await CloudService.getFalsePositives();
            // Handle paginated response structure { total, items }
            const reports = response.items ? response.items : response;
            const reportsArray = Array.isArray(reports) ? reports : [];
            setData(reportsArray.map(item => ({ ...item, key: item.id })));
        } catch (error) {
            console.error("Failed to fetch false positive reports:", error);
            message.error("Failed to fetch false positive reports");
            setData([]);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const handleReview = (record) => {
        setSelectedReport(record);
        setAdminNotes(record.admin_notes || '');
        setIsModalVisible(true);
    };

    const handleAction = async (status) => {
        try {
            await CloudService.updateFalsePositiveStatus(selectedReport.id, status, adminNotes);
            message.success(`Report ${status} successfully`);
            setIsModalVisible(false);
            fetchData();
        } catch (error) {
            message.error(`Failed to ${status} report`);
        }
    };

    const columns = [
        { title: 'IOC Value', dataIndex: 'ioc_value', key: 'ioc_value' },
        {
            title: 'Status',
            dataIndex: 'status',
            key: 'status',
            render: (status) => {
                let color = 'orange';
                if (status === 'approved') color = 'green';
                if (status === 'rejected') color = 'red';
                return <Tag color={color}>{status.toUpperCase()}</Tag>;
            },
            filters: [
                { text: 'Pending', value: 'pending' },
                { text: 'Approved', value: 'approved' },
                { text: 'Rejected', value: 'rejected' },
            ],
            onFilter: (value, record) => record.status === value,
        },
        { title: 'Customer ID', dataIndex: 'customer_id', key: 'customer_id' },
        { title: 'Reason', dataIndex: 'reason', key: 'reason', ellipsis: true },
        {
            title: 'Reported At',
            dataIndex: 'reported_at',
            key: 'reported_at',
            render: (d) => d ? dayjs(d).tz().format('YYYY-MM-DD HH:mm:ss') : '-',
            sorter: (a, b) => dayjs(a.reported_at).valueOf() - dayjs(b.reported_at).valueOf(),
        },
        {
            title: 'Action',
            key: 'action',
            render: (_, record) => (
                <Tooltip title="Review Report">
                    <Button
                        type="primary"
                        ghost
                        icon={<EyeOutlined />}
                        onClick={() => handleReview(record)}
                    />
                </Tooltip>
            ),
        },
    ];

    return (
        <div className="fade-in">
            <Card
                title="False Positive Report Queue"
                extra={<Button icon={<ReloadOutlined />} onClick={fetchData}>Refresh</Button>}
            >
                <div style={{ marginBottom: 16 }}>
                    <Space>
                        <span>Filter by Status:</span>
                        <Button type={!searchText ? 'primary' : 'default'} onClick={() => setSearchText('')}>All</Button>
                        <Button type={searchText === 'pending' ? 'primary' : 'default'} onClick={() => setSearchText('pending')}>Pending</Button>
                        <Button type={searchText === 'approved' ? 'primary' : 'default'} onClick={() => setSearchText('approved')}>Approved</Button>
                        <Button type={searchText === 'rejected' ? 'primary' : 'default'} onClick={() => setSearchText('rejected')}>Rejected</Button>
                    </Space>
                </div>
                <Table
                    columns={columns}
                    dataSource={data.filter(item => !searchText || item.status === searchText)}
                    loading={loading}
                    rowKey="id"
                />
            </Card>

            <Modal
                title="Review False Positive Report"
                open={isModalVisible}
                onCancel={() => setIsModalVisible(false)}
                footer={[
                    <Button key="reject" danger onClick={() => handleAction('rejected')}>
                        Reject Report
                    </Button>,
                    <Button key="approve" type="primary" onClick={() => handleAction('approved')}>
                        Approve (Remove IOC)
                    </Button>,
                ]}
            >
                {selectedReport && (
                    <Space direction="vertical" style={{ width: '100%' }} size="large">
                        <Descriptions bordered column={1} size="small">
                            <Descriptions.Item label="IOC Value">{selectedReport.ioc_value}</Descriptions.Item>
                            <Descriptions.Item label="Reported By">{selectedReport.customer_id}</Descriptions.Item>
                            <Descriptions.Item label="Date">{dayjs(selectedReport.reported_at).tz().format('YYYY-MM-DD HH:mm:ss')}</Descriptions.Item>
                            <Descriptions.Item label="User Reason">{selectedReport.reason}</Descriptions.Item>
                        </Descriptions>

                        <div>
                            <div style={{ marginBottom: 8 }}>Admin Notes:</div>
                            <Input.TextArea
                                rows={3}
                                value={adminNotes}
                                onChange={(e) => setAdminNotes(e.target.value)}
                                placeholder="Add internal notes about this decision..."
                            />
                        </div>
                    </Space>
                )}
            </Modal>
        </div>
    );
};

export default CloudAdminPanel;
