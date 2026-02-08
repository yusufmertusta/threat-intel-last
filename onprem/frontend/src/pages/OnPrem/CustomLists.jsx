import React, { useState, useEffect } from 'react';
import { Table, Button, Input, Card, Tag, Space, Modal, Form, message, Switch, Typography, Upload, Select, Checkbox, Divider, Tabs, InputNumber, Radio } from 'antd';
import { PlusOutlined, DeleteOutlined, SearchOutlined, UploadOutlined, ReloadOutlined, CloudUploadOutlined, FilterOutlined, StopOutlined, BlockOutlined } from '@ant-design/icons';
import { OnPremService } from '../../services/api';

const { Text, Title } = Typography;
const { Option } = Select;
const { TextArea } = Input;

const isIP = (value) => {
    // Basic IPv4 or CIDR check
    const ipPattern = /^(\d{1,3}\.){3}\d{1,3}(\/\d{1,2})?$/;
    return ipPattern.test(value);
};

const CustomLists = () => {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState([]);
    const [rules, setRules] = useState([]);
    const [selectedRule, setSelectedRule] = useState(null);
    const [ruleLogs, setRuleLogs] = useState([]);
    const [isModalVisible, setIsModalVisible] = useState(false);
    const [isRuleModalVisible, setIsRuleModalVisible] = useState(false);
    const [form] = Form.useForm();
    const [ruleForm] = Form.useForm();
    const [searchText, setSearchText] = useState('');
    const [listType, setListType] = useState('blacklist');
    const [itemType, setItemType] = useState('ip'); // 'ip' or 'domain' for modal
    const [activeTab, setActiveTab] = useState('manual');

    const fetchData = async () => {
        try {
            setLoading(true);
            const [lists, rulesData] = await Promise.all([
                OnPremService.getCustomLists().catch(() => []),
                OnPremService.getThreatLogRules().catch(() => [])
            ]);
            const listsArray = Array.isArray(lists) ? lists : [];
            const rulesArray = Array.isArray(rulesData) ? rulesData : [];
            setData(listsArray.map(item => ({ ...item, key: item.id })));
            setRules(rulesArray.map(rule => ({ ...rule, key: rule.id })));
        } catch (error) {
            console.error("Failed to fetch data:", error);
            message.error("Failed to fetch custom lists");
            setData([]);
            setRules([]);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const handleAdd = async (values) => {
        try {
            const newItem = {
                customer_id: "CUST-001",
                list_type: values.type,
                ioc_value: values.value,
                description: values.description,
                shared_with_cloud: values.shared || false,
            };

            await OnPremService.addCustomListItem(newItem);
            message.success('Item added successfully');
            setIsModalVisible(false);
            form.resetFields();
            fetchData();
        } catch (error) {
            message.error(error.response?.data?.detail || "Failed to add item");
        }
    };

    const handleDelete = async (id) => {
        try {
            await OnPremService.deleteCustomListItem(id);
            message.success('Item deleted successfully');
            fetchData();
        } catch (error) {
            message.error("Failed to delete item");
        }
    };

    // Smart List Rule Creation using Backend API
    const handleCreateRule = async (values) => {
        try {
            await OnPremService.createThreatLogRule({
                name: values.name,
                description: values.description,
                filter_severity: values.filter_severity,
                filter_log_type: values.filter_log_type,
                filter_source_country: values.filter_source_country,
                filter_source_ip: values.filter_source_ip,
                filter_threat_name: values.filter_threat_name,
                is_blocking: values.is_blocking || false
            });
            message.success('Smart list rule created successfully');
            setIsRuleModalVisible(false);
            ruleForm.resetFields();
            fetchData();
        } catch (error) {
            message.error("Failed to create rule");
        }
    };

    // Toggle blocking for a rule
    const handleToggleBlocking = async (ruleId, isBlocking) => {
        try {
            await OnPremService.toggleThreatRuleBlocking(ruleId, isBlocking);
            message.success(`Blocking ${isBlocking ? 'enabled' : 'disabled'}`);
            fetchData();
        } catch (error) {
            message.error("Failed to update blocking status");
        }
    };

    // Load ThreatLogs for selected rule
    const handleRuleSelect = async (ruleId) => {
        if (!ruleId) {
            setSelectedRule(null);
            setRuleLogs([]);
            return;
        }
        try {
            const result = await OnPremService.getThreatLogRuleWithLogs(ruleId);
            setSelectedRule(result.rule);
            setRuleLogs(result.logs || []);
        } catch (error) {
            message.error("Failed to load rule logs");
        }
    };

    const handleDeleteRule = async (ruleId) => {
        try {
            await OnPremService.deleteThreatLogRule(ruleId);
            message.success('Rule deleted');
            setSelectedRule(null);
            setRuleLogs([]);
            fetchData();
        } catch (error) {
            message.error("Failed to delete rule");
        }
    };

    const columns = [
        {
            title: 'Type',
            dataIndex: 'list_type',
            key: 'list_type',
            render: (type) => <Tag color={type === 'blacklist' ? 'error' : 'success'}>{type?.toUpperCase()}</Tag>,
        },
        {
            title: 'Value (IP/Domain)',
            dataIndex: 'ioc_value',
            key: 'ioc_value',
        },
        {
            title: 'Description',
            dataIndex: 'description',
            key: 'description',
            ellipsis: true,
        },
        {
            title: 'Shared',
            dataIndex: 'shared_with_cloud',
            key: 'shared_with_cloud',
            render: (shared) => shared ? <Tag color="blue">Cloud</Tag> : <Tag>Local</Tag>,
        },
        {
            title: 'Date Added',
            dataIndex: 'created_at',
            key: 'created_at',
            render: (date) => date ? new Date(date).toLocaleString() : '-',
        },
        {
            title: 'Action',
            key: 'action',
            render: (_, record) => (
                <Button
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    onClick={() => handleDelete(record.id)}
                />
            ),
        },
    ];

    const ruleColumns = [
        { title: 'Name', dataIndex: 'name', key: 'name' },
        { title: 'Severity', dataIndex: 'filter_severity', key: 'filter_severity', render: (v) => v || 'All' },
        { title: 'Log Type', dataIndex: 'filter_log_type', key: 'filter_log_type', render: (v) => v || 'All' },
        { title: 'Country', dataIndex: 'filter_source_country', key: 'filter_source_country', render: (v) => v || 'All' },
        {
            title: 'URL',
            dataIndex: 'file_url',
            key: 'file_url',
            render: (url) => url ? (
                <a
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ fontFamily: 'monospace', fontSize: 12 }}
                >
                    {url}
                </a>
            ) : '-'
        },
        {
            title: 'Blocking',
            dataIndex: 'is_blocking',
            key: 'is_blocking',
            render: (isBlocking, record) => (
                <Checkbox
                    checked={isBlocking}
                    onChange={(e) => handleToggleBlocking(record.id, e.target.checked)}
                />
            ),
        },
        {
            title: 'Action',
            key: 'action',
            render: (_, record) => (
                <Space>
                    <Button size="small" onClick={() => handleRuleSelect(record.id)}>View Logs</Button>
                    <Button size="small" danger onClick={() => handleDeleteRule(record.id)}>Delete</Button>
                </Space>
            ),
        },
    ];

    const tabItems = [
        {
            key: 'manual',
            label: 'Manual Lists',
            children: (
                <>
                    <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
                        <Space>
                            <Button
                                type={listType === 'blacklist' ? 'primary' : 'default'}
                                danger={listType === 'blacklist'}
                                onClick={() => setListType('blacklist')}
                            >
                                Blacklist
                            </Button>
                            <Button
                                type={listType === 'whitelist' ? 'primary' : 'default'}
                                style={{
                                    backgroundColor: listType === 'whitelist' ? '#52c41a' : undefined,
                                    borderColor: listType === 'whitelist' ? '#52c41a' : '#52c41a',
                                    color: listType === 'whitelist' ? '#fff' : '#52c41a'
                                }}
                                onClick={() => setListType('whitelist')}
                            >
                                Whitelist
                            </Button>
                        </Space>
                        <Input
                            placeholder="Search IP or Domain"
                            prefix={<SearchOutlined />}
                            onChange={e => setSearchText(e.target.value)}
                            style={{ width: 300 }}
                        />
                    </div>

                    {/* IP Addresses Section */}
                    <div style={{ marginBottom: 24 }}>
                        <Title level={5}>IP Addresses / CIDR</Title>
                        <Table
                            columns={columns.filter(c => c.key !== 'list_type')}
                            dataSource={data.filter(item =>
                                item.list_type === listType &&
                                isIP(item.ioc_value) &&
                                item.ioc_value?.toLowerCase().includes(searchText.toLowerCase())
                            )}
                            loading={loading}
                            rowKey="id"
                            pagination={{ pageSize: 10 }}
                            size="small"
                        />
                    </div>

                    {/* Domains Section */}
                    <div>
                        <Title level={5}>Domains</Title>
                        <Table
                            columns={columns.filter(c => c.key !== 'list_type')}
                            dataSource={data.filter(item =>
                                item.list_type === listType &&
                                !isIP(item.ioc_value) &&
                                item.ioc_value?.toLowerCase().includes(searchText.toLowerCase())
                            )}
                            loading={loading}
                            rowKey="id"
                            pagination={{ pageSize: 10 }}
                            size="small"
                        />
                    </div>
                </>
            ),
        },
        {
            key: 'smart',
            label: 'Smart Lists (ThreatLog Rules)',
            children: (
                <>
                    <div style={{ marginBottom: 16 }}>
                        <Space>
                            <Button type="primary" icon={<FilterOutlined />} onClick={() => setIsRuleModalVisible(true)}>
                                Create Smart List
                            </Button>
                            {rules.length > 0 && (
                                <Select
                                    placeholder="Select a rule to view logs"
                                    style={{ width: 300 }}
                                    allowClear
                                    onChange={handleRuleSelect}
                                >
                                    {rules.map(rule => (
                                        <Option key={rule.id} value={rule.id}>{rule.name}</Option>
                                    ))}
                                </Select>
                            )}
                        </Space>
                    </div>

                    <Table
                        columns={ruleColumns}
                        dataSource={rules}
                        loading={loading}
                        rowKey="id"
                        style={{ marginBottom: 24 }}
                    />

                    {selectedRule && (
                        <Card title={`Matching ThreatLogs for "${selectedRule.name}" (${ruleLogs.length})`} size="small">
                            <Table
                                columns={[
                                    { title: 'Source IP', dataIndex: 'source_ip', key: 'source_ip' },
                                    { title: 'Severity', dataIndex: 'severity', key: 'severity', render: (s) => <Tag color={s === 'critical' ? 'red' : s === 'high' ? 'orange' : 'blue'}>{s}</Tag> },
                                    { title: 'Type', dataIndex: 'type', key: 'type' },
                                    { title: 'Country', dataIndex: 'source_country', key: 'source_country' },
                                    { title: 'Threat', dataIndex: 'threat_id_name', key: 'threat_id_name', ellipsis: true },
                                    { title: 'Date', dataIndex: 'log_datetime', key: 'log_datetime', render: (d) => d ? new Date(d).toLocaleString() : '-' },
                                ]}
                                dataSource={ruleLogs.map(log => ({ ...log, key: log.id }))}
                                pagination={{ pageSize: 10 }}
                                size="small"
                            />
                        </Card>
                    )}
                </>
            ),
        },
    ];

    return (
        <div className="fade-in">
            <Card
                title="Custom List Management"
                extra={
                    <Space>
                        <Upload
                            accept=".csv,.json,.xls,.xlsx"
                            showUploadList={false}
                            beforeUpload={(file) => {
                                const formData = new FormData();
                                formData.append('file', file);
                                formData.append('target_list', listType);

                                message.loading({ content: 'Importing...', key: 'import' });

                                OnPremService.importCustomList(formData)
                                    .then((res) => {
                                        message.success({
                                            content: `Imported ${res.imported_count} items. (${res.skipped_count} skipped)`,
                                            key: 'import',
                                            duration: 5
                                        });
                                        if (res.validation_errors && res.validation_errors.length > 0) {
                                            Modal.warning({
                                                title: 'Validation Errors',
                                                content: (
                                                    <div style={{ maxHeight: '300px', overflow: 'auto' }}>
                                                        <ul>
                                                            {res.validation_errors.map((err, i) => <li key={i}>{err}</li>)}
                                                        </ul>
                                                    </div>
                                                )
                                            });
                                        }
                                        fetchData();
                                    })
                                    .catch((err) => {
                                        message.error({
                                            content: err.response?.data?.detail || 'Import failed',
                                            key: 'import'
                                        });
                                    });
                                return false; // Prevent auto upload
                            }}
                        >
                            <Button icon={<UploadOutlined />}>Import</Button>
                        </Upload>
                        <Button icon={<ReloadOutlined />} onClick={fetchData}>Refresh</Button>
                        <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsModalVisible(true)}>
                            Add Item
                        </Button>
                    </Space>
                }
            >
                <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} />
            </Card>

            {/* Add Manual Item Modal */}
            <Modal
                title="Add Custom List Item"
                open={isModalVisible}
                onCancel={() => setIsModalVisible(false)}
                footer={null}
            >
                <Form form={form} layout="vertical" onFinish={handleAdd}>
                    <Form.Item name="type" label="List Type" rules={[{ required: true }]} initialValue="blacklist">
                        <Select>
                            <Option value="blacklist">Blacklist</Option>
                            <Option value="whitelist">Whitelist</Option>
                        </Select>
                    </Form.Item>

                    <Form.Item name="item_type" label="Item Category" initialValue="ip">
                        <Radio.Group onChange={(e) => setItemType(e.target.value)}>
                            <Radio.Button value="ip">IP / CIDR</Radio.Button>
                            <Radio.Button value="domain">Domain</Radio.Button>
                        </Radio.Group>
                    </Form.Item>

                    <Form.Item
                        name="value"
                        label={itemType === 'ip' ? "IP Address" : "Domain Name"}
                        rules={[
                            { required: true },
                            ({ getFieldValue }) => ({
                                validator(_, value) {
                                    if (!value) return Promise.resolve();
                                    const type = getFieldValue('item_type');
                                    if (type === 'ip' && !isIP(value)) {
                                        return Promise.reject(new Error('Invalid IP Address or CIDR format'));
                                    }
                                    if (type === 'domain' && isIP(value)) {
                                        return Promise.reject(new Error('Please enter a valid Domain, not an IP'));
                                    }
                                    return Promise.resolve();
                                },
                            }),
                        ]}
                    >
                        <Input placeholder={itemType === 'ip' ? "e.g. 192.168.1.1 or 10.0.0.0/24" : "e.g. malicious.com"} />
                    </Form.Item>
                    <Form.Item name="description" label="Description">
                        <TextArea rows={2} placeholder="Reason for listing" />
                    </Form.Item>
                    <Form.Item name="shared" valuePropName="checked">
                        <Checkbox>Share with Cloud</Checkbox>
                    </Form.Item>
                    <Form.Item>
                        <Button type="primary" htmlType="submit" block>
                            Add to List
                        </Button>
                    </Form.Item>
                </Form>
            </Modal>

            {/* Create Smart List Rule Modal */}
            <Modal
                title="Create Smart List (ThreatLog Rule)"
                open={isRuleModalVisible}
                onCancel={() => setIsRuleModalVisible(false)}
                footer={null}
                width={600}
            >
                <Form form={ruleForm} layout="vertical" onFinish={handleCreateRule}>
                    <Form.Item name="name" label="Rule Name" rules={[{ required: true }]}>
                        <Input placeholder="e.g. Critical Threats from Turkey" />
                    </Form.Item>
                    <Form.Item name="description" label="Description">
                        <TextArea rows={2} placeholder="Describe this smart list" />
                    </Form.Item>

                    <div style={{ background: 'rgba(255, 255, 255, 0.04)', border: '1px solid rgba(255, 255, 255, 0.1)', padding: 16, borderRadius: 8, marginBottom: 16 }}>
                        <h4 style={{ marginTop: 0, color: 'inherit' }}>Filter Criteria (ThreatLogs)</h4>
                        <Space direction="vertical" style={{ width: '100%' }}>
                            <Form.Item name="filter_severity" label="Severity" style={{ marginBottom: 8 }}>
                                <Select allowClear placeholder="All Severities">
                                    <Option value="critical">Critical</Option>
                                    <Option value="high">High</Option>
                                    <Option value="medium">Medium</Option>
                                    <Option value="low">Low</Option>
                                    <Option value="info">Info</Option>
                                </Select>
                            </Form.Item>
                            <Form.Item name="filter_log_type" label="Log Type" style={{ marginBottom: 8 }}>
                                <Select allowClear placeholder="All Types">
                                    <Option value="Vulnerability">Vulnerability</Option>
                                    <Option value="Spyware">Spyware</Option>
                                    <Option value="Traffic">Traffic</Option>
                                    <Option value="Firewall">Firewall</Option>
                                    <Option value="Web">Web</Option>
                                    <Option value="DNS">DNS</Option>
                                </Select>
                            </Form.Item>
                            <Form.Item name="filter_source_country" label="Source Country" style={{ marginBottom: 8 }}>
                                <Input placeholder="e.g. Turkey" />
                            </Form.Item>
                            <Form.Item name="filter_source_ip" label="Source IP Contains" style={{ marginBottom: 8 }}>
                                <Input placeholder="e.g. 192.168" />
                            </Form.Item>
                            <Form.Item name="filter_threat_name" label="Threat Name Contains" style={{ marginBottom: 8 }}>
                                <Input placeholder="e.g. malware" />
                            </Form.Item>
                        </Space>
                    </div>

                    <Form.Item name="is_blocking" valuePropName="checked">
                        <Checkbox>
                            <Space>
                                <BlockOutlined />
                                <span>Block traffic matching this rule</span>
                            </Space>
                        </Checkbox>
                    </Form.Item>

                    <Form.Item>
                        <Button type="primary" htmlType="submit" block>
                            Create Smart List
                        </Button>
                    </Form.Item>
                </Form>
            </Modal>
        </div>
    );
};

export default CustomLists;
