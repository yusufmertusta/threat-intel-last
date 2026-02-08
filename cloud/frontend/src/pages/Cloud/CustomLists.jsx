import React, { useState, useEffect } from 'react';
import { Table, Button, Input, Card, Tag, Space, Modal, Form, message, Switch, Select, Checkbox, Tabs, InputNumber, Upload } from 'antd';
import { PlusOutlined, DeleteOutlined, SearchOutlined, UploadOutlined, ReloadOutlined, BlockOutlined, FilterOutlined, InboxOutlined, FileExcelOutlined, CheckOutlined, CloseOutlined } from '@ant-design/icons';
import { CloudService } from '../../services/api';

const { Option } = Select;
const { TextArea } = Input;
const { Dragger } = Upload;
const { TabPane } = Tabs;

const CloudCustomLists = () => {
    const [loading, setLoading] = useState(true);
    const [data, setData] = useState([]);
    const [rules, setRules] = useState([]);
    const [selectedRule, setSelectedRule] = useState(null);
    const [ruleIOCs, setRuleIOCs] = useState([]);
    const [isModalVisible, setIsModalVisible] = useState(false);
    const [isRuleModalVisible, setIsRuleModalVisible] = useState(false);
    const [isImportModalVisible, setIsImportModalVisible] = useState(false);
    const [form] = Form.useForm();
    const [ruleForm] = Form.useForm();
    const [importForm] = Form.useForm();
    const [fileList, setFileList] = useState([]);
    const [searchText, setSearchText] = useState('');
    const [listType, setListType] = useState('blacklist');
    const [activeTab, setActiveTab] = useState('manual');

    const fetchData = async () => {
        try {
            setLoading(true);
            const [lists, rulesData] = await Promise.all([
                CloudService.getCustomLists().catch(() => []),
                CloudService.getCustomListRules().catch(() => [])
            ]);
            // Safety check: ensure arrays before calling .map()
            const listsArray = Array.isArray(lists) ? lists : [];
            const rulesArray = Array.isArray(rulesData) ? rulesData : [];
            setData(listsArray.map(item => ({ ...item, key: item.id })));
            setRules(rulesArray.map(rule => ({ ...rule, key: rule.id })));
        } catch (error) {
            console.error("Failed to fetch custom lists:", error);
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
                license_key: "CLOUD-ADMIN",
                list_type: values.type,
                ioc_value: values.value,
                description: values.description,
                shared_with_cloud: true,
            };

            await CloudService.addCustomListItem(newItem);
            message.success('Item added successfully');
            setIsModalVisible(false);
            form.resetFields();
            fetchData();
        } catch (error) {
            message.error("Failed to add item");
        }
    };

    const handleDelete = async (id) => {
        try {
            await CloudService.deleteCustomListItem(id);
            message.success('Item deleted successfully');
            fetchData();
        } catch (error) {
            message.error("Failed to delete item");
        }
    };

    // Smart List Rule Creation
    const handleCreateRule = async (values) => {
        try {
            await CloudService.createCustomListRule({
                name: values.name,
                description: values.description,
                filter_ioc_type: values.filter_ioc_type,
                filter_min_reputation: values.filter_min_reputation,
                filter_max_reputation: values.filter_max_reputation,
                filter_search: values.filter_search,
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
            await CloudService.toggleRuleBlocking(ruleId, isBlocking);
            message.success(`Blocking ${isBlocking ? 'enabled' : 'disabled'}`);
            fetchData();
        } catch (error) {
            message.error("Failed to update blocking status");
        }
    };

    // Load IOCs for selected rule
    const handleRuleSelect = async (ruleId) => {
        if (!ruleId) {
            setSelectedRule(null);
            setRuleIOCs([]);
            return;
        }
        try {
            const result = await CloudService.getCustomListRuleWithIOCs(ruleId);
            setSelectedRule(result.rule);
            setRuleIOCs(result.iocs);
        } catch (error) {
            message.error("Failed to load rule IOCs");
        }
    };

    // IP Import
    const handleImport = async (values) => {
        try {
            if (fileList.length > 0) {
                const fd = new FormData();
                const fileToUpload = fileList[0].originFileObj || fileList[0];
                fd.append('file', fileToUpload);
                fd.append('list_type', values.list_type || 'blacklist');

                const result = await CloudService.importCustomListFile(fd);

                if (result.invalid_count > 0) {
                    message.warning(`Imported ${result.added_count} items. ${result.invalid_count} invalid/skipped.`);
                } else {
                    message.success(`Successfully imported ${result.added_count} items from file`);
                }
            } else {
                message.error("Please select a file.");
                return;
            }

            setIsImportModalVisible(false);
            importForm.resetFields();
            setFileList([]);
            fetchData();
        } catch (error) {
            console.error(error);
            message.error("Failed to import items");
        }
    };

    const uploadProps = {
        onRemove: (file) => {
            setFileList((prev) => {
                const index = prev.indexOf(file);
                const newFileList = prev.slice();
                newFileList.splice(index, 1);
                return newFileList;
            });
        },
        beforeUpload: (file) => {
            const isCsvOrExcel = file.type === 'text/csv' || file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' || file.name.endsWith('.csv') || file.name.endsWith('.xlsx');
            if (!isCsvOrExcel) {
                message.error(`${file.name} is not a CSV or Excel file`);
                return Upload.LIST_IGNORE;
            }
            setFileList([file]); // Only keep one file
            return false;
        },
        fileList,
    };

    const handleDeleteRule = async (ruleId) => {
        try {
            await CloudService.deleteCustomListRule(ruleId);
            message.success('Rule deleted');
            setSelectedRule(null);
            setRuleIOCs([]);
            fetchData();
        } catch (error) {
            message.error("Failed to delete rule");
        }
    };

    const handleApprove = async (id) => {
        try {
            await CloudService.approveCustomListItem(id);
            message.success('Item approved successfully');
            fetchData();
        } catch (error) {
            message.error("Failed to approve item");
        }
    };

    const handleReject = async (id) => {
        try {
            await CloudService.rejectCustomListItem(id);
            message.success('Item rejected');
            fetchData();
        } catch (error) {
            message.error("Failed to reject item");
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
            title: 'Date Added',
            dataIndex: 'created_at',
            key: 'created_at',
            render: (date) => new Date(date).toLocaleString(),
            sorter: (a, b) => new Date(a.created_at) - new Date(b.created_at),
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
        { title: 'Type Filter', dataIndex: 'filter_ioc_type', key: 'filter_ioc_type', render: (v) => v || 'All' },
        { title: 'Min Rep', dataIndex: 'filter_min_reputation', key: 'filter_min_reputation', render: (v) => v ?? '-' },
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
                    <Button size="small" onClick={() => handleRuleSelect(record.id)}>View IOCs</Button>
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
                    <Table
                        columns={columns.filter(c => c.key !== 'list_type')}
                        dataSource={data.filter(item =>
                            item.list_type === listType &&
                            (item.status === 'active' || !item.status) && // Show active or legacy (no status) items locally
                            item.ioc_value.toLowerCase().includes(searchText.toLowerCase())
                        )}
                        loading={loading}
                        rowKey="id"
                    />
                </>
            ),
        },
        {
            key: 'smart',
            label: 'Smart Lists (Dynamic Rules)',
            children: (
                <>
                    <div style={{ marginBottom: 16 }}>
                        <Space>
                            <Button type="primary" icon={<FilterOutlined />} onClick={() => setIsRuleModalVisible(true)}>
                                Create Smart List
                            </Button>
                            {rules.length > 0 && (
                                <Select
                                    placeholder="Select a rule to view IOCs"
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
                        <Card title={`Matching IOCs for "${selectedRule.name}" (${ruleIOCs.length})`} size="small">
                            <Table
                                columns={[
                                    { title: 'IOC Value', dataIndex: 'ioc_value', key: 'ioc_value' },
                                    { title: 'Type', dataIndex: 'ioc_type', key: 'ioc_type' },
                                    { title: 'Reputation', dataIndex: 'reputation_score', key: 'reputation_score' },
                                ]}
                                dataSource={ruleIOCs.map(ioc => ({ ...ioc, key: ioc.id }))}
                                pagination={{ pageSize: 10 }}
                                size="small"
                            />
                        </Card>
                    )}
                </>
            ),
        },
        {
            key: 'pending',
            label: (
                <span>
                    Pending Reviews
                    {data.filter(item => item.status === 'pending').length > 0 && (
                        <Tag color="red" style={{ marginLeft: 8 }}>
                            {data.filter(item => item.status === 'pending').length}
                        </Tag>
                    )}
                </span>
            ),
            children: (
                <Table
                    columns={[
                        ...columns.filter(c => c.key !== 'action'),
                        {
                            title: 'Source Customer',
                            dataIndex: 'customer_id',
                            key: 'customer_id',
                        },
                        {
                            title: 'Action',
                            key: 'action',
                            render: (_, record) => (
                                <Space>
                                    <Button
                                        type="primary"
                                        size="small"
                                        icon={<CheckOutlined />}
                                        onClick={() => handleApprove(record.id)}
                                        style={{ backgroundColor: '#52c41a', borderColor: '#52c41a' }}
                                    >
                                        Approve
                                    </Button>
                                    <Button
                                        type="primary"
                                        danger
                                        size="small"
                                        icon={<CloseOutlined />}
                                        onClick={() => handleReject(record.id)}
                                    >
                                        Reject
                                    </Button>
                                    <Button
                                        type="text"
                                        danger
                                        icon={<DeleteOutlined />}
                                        onClick={() => handleDelete(record.id)}
                                    />
                                </Space>
                            ),
                        },
                    ]}
                    dataSource={data.filter(item => item.status === 'pending')}
                    loading={loading}
                    rowKey="id"
                />
            )
        }
    ];

    return (
        <div className="fade-in">
            <Card
                title="Global Cloud List Management"
                extra={
                    <Space>
                        <Button icon={<ReloadOutlined />} onClick={fetchData}>Refresh</Button>
                        <Button icon={<UploadOutlined />} onClick={() => setIsImportModalVisible(true)}>
                            Import List
                        </Button>
                        <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsModalVisible(true)}>
                            Add Global Item
                        </Button>
                    </Space>
                }
            >
                <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} />
            </Card>

            {/* Add Manual Item Modal */}
            <Modal
                title="Add Global List Item"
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
                    <Form.Item name="value" label="IP Address or Domain" rules={[{ required: true }]}>
                        <Input placeholder="e.g. 192.168.1.1 or malicious.com" />
                    </Form.Item>
                    <Form.Item name="description" label="Description" rules={[{ required: true }]}>
                        <TextArea rows={2} placeholder="Reason for global listing" />
                    </Form.Item>
                    <Form.Item>
                        <Button type="primary" htmlType="submit" block>
                            Add to Global List
                        </Button>
                    </Form.Item>
                </Form>
            </Modal>

            {/* Create Smart List Rule Modal */}
            <Modal
                title="Create Smart List (Dynamic Rule)"
                open={isRuleModalVisible}
                onCancel={() => setIsRuleModalVisible(false)}
                footer={null}
                width={600}
            >
                <Form form={ruleForm} layout="vertical" onFinish={handleCreateRule}>
                    <Form.Item name="name" label="Rule Name" rules={[{ required: true }]}>
                        <Input placeholder="e.g. High-Risk IPs" />
                    </Form.Item>
                    <Form.Item name="description" label="Description">
                        <TextArea rows={2} placeholder="Describe this smart list" />
                    </Form.Item>

                    <div style={{ background: 'rgba(255, 255, 255, 0.04)', border: '1px solid rgba(255, 255, 255, 0.1)', padding: 16, borderRadius: 8, marginBottom: 16 }}>
                        <h4 style={{ marginTop: 0, color: 'inherit' }}>Filter Criteria</h4>
                        <Space direction="vertical" style={{ width: '100%' }}>
                            <Form.Item name="filter_ioc_type" label="IOC Type" style={{ marginBottom: 8 }}>
                                <Select allowClear placeholder="All Types">
                                    <Option value="ip">IP</Option>
                                    <Option value="domain">Domain</Option>
                                    <Option value="hash">Hash</Option>
                                </Select>
                            </Form.Item>
                            <Space>
                                <Form.Item name="filter_min_reputation" label="Min Reputation" style={{ marginBottom: 8 }}>
                                    <InputNumber min={0} max={100} placeholder="0" />
                                </Form.Item>
                                <Form.Item name="filter_max_reputation" label="Max Reputation" style={{ marginBottom: 8 }}>
                                    <InputNumber min={0} max={100} placeholder="100" />
                                </Form.Item>
                            </Space>
                            <Form.Item name="filter_search" label="Contains Text" style={{ marginBottom: 8 }}>
                                <Input placeholder="e.g. .ru or 192.168" />
                            </Form.Item>
                        </Space>
                    </div>

                    <Form.Item name="is_blocking" valuePropName="checked">
                        <Checkbox>
                            <Space>
                                <BlockOutlined />
                                <span>Block traffic matching IOCs in this list</span>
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

            {/* Import List Modal */}
            <Modal
                title="Import List (File)"
                open={isImportModalVisible}
                onCancel={() => setIsImportModalVisible(false)}
                footer={null}
            >
                <Form form={importForm} layout="vertical" onFinish={handleImport} initialValues={{ list_type: "blacklist" }}>
                    <Form.Item name="list_type" label="Target List" rules={[{ required: true }]}>
                        <Select>
                            <Option value="blacklist">Blacklist</Option>
                            <Option value="whitelist">Whitelist</Option>
                        </Select>
                    </Form.Item>

                    <Dragger {...uploadProps} style={{ marginBottom: 20 }}>
                        <p className="ant-upload-drag-icon">
                            <InboxOutlined />
                        </p>
                        <p className="ant-upload-text">Click or drag file to this area to upload</p>
                        <p className="ant-upload-hint">
                            Support for single CSV or Excel file upload. Required column: 'value'. Optional: 'description'.
                        </p>
                    </Dragger>

                    <Form.Item>
                        <Button type="primary" htmlType="submit" block icon={<UploadOutlined />}>
                            Import
                        </Button>
                    </Form.Item>
                </Form>
            </Modal>
        </div>
    );
};

export default CloudCustomLists;
