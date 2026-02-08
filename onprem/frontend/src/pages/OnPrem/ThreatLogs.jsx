import React, { useState, useEffect } from 'react';
import { Table, Tag, Card, Button, Modal, Form, Input, message, Tooltip, Typography, Space, Radio } from 'antd';
import { ReloadOutlined, FlagOutlined, GlobalOutlined, DesktopOutlined, CloudOutlined } from '@ant-design/icons';
import { getThreatLogs, reportFalsePositive } from '../../services/api';
import { formatDate, formatDateAsIs } from '../../utils/dateUtils';

const { Text } = Typography;

function ThreatLogs() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [selectedLog, setSelectedLog] = useState(null);
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);
  const [filter, setFilter] = useState('all'); // 'all', 'local', 'gip', 'gdomain'
  const [searchText, setSearchText] = useState('');

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const data = await getThreatLogs({ filter, search: searchText });
      setLogs(data);
    } catch (error) {
      console.error("Failed to fetch logs:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 10000);
    return () => clearInterval(interval);
  }, [filter, searchText]);

  const handleReportClick = (record) => {
    setSelectedLog(record);
    setIsModalVisible(true);
    form.resetFields();
  };

  const handleSubmitReport = async () => {
    try {
      const values = await form.validateFields();
      setSubmitting(true);

      await reportFalsePositive({
        ioc_value: selectedLog.source_ip,
        reason: values.reason
      });

      message.success('Report submitted successfully!');
      setIsModalVisible(false);
    } catch (error) {
      console.error("Report failed", error);
      message.error('Failed to submit report.');
    } finally {
      setSubmitting(false);
    }
  };

  const getSeverityColor = (severity) => {
    const colors = {
      critical: { bg: 'rgba(248, 81, 73, 0.15)', color: '#f85149' },
      high: { bg: 'rgba(219, 109, 40, 0.15)', color: '#db6d28' },
      medium: { bg: 'rgba(210, 153, 34, 0.15)', color: '#d29922' },
      low: { bg: 'rgba(63, 185, 80, 0.15)', color: '#3fb950' },
    };
    return colors[severity?.toLowerCase()] || { bg: '#21262d', color: '#8b949e' };
  };

  const getSourceDisplay = (sourceFlag) => {
    if (sourceFlag === 'M') {
      return { label: 'Local', color: '#3fb950', icon: <DesktopOutlined /> };
    } else if (sourceFlag === 'A') {
      return { label: 'Auto', color: '#58a6ff', icon: <CloudOutlined /> };
    }
    return { label: 'Local', color: '#3fb950', icon: <DesktopOutlined /> };
  };

  const isGlobal = ['gip', 'gdomain'].includes(filter);

  const columns = [
    {
      title: 'Last Seen',
      dataIndex: 'last_seen',
      key: 'last_seen',
      width: 150,
      render: (text) => <Text style={{ color: 'var(--text-primary)', fontSize: 12, fontWeight: 'bold' }}>{formatDateAsIs(text)}</Text>,
    },
    {
      title: 'First Seen',
      dataIndex: 'log_datetime',
      key: 'log_datetime',
      width: 150,
      render: (text) => <Text style={{ color: '#8b949e', fontSize: 12 }}>{formatDateAsIs(text)}</Text>,
    },
    ...(!isGlobal ? [{
      title: 'Source',
      dataIndex: 'source_flag',
      key: 'source_flag',
      width: 80,
      render: (sourceFlag) => {
        const { label, color, icon } = getSourceDisplay(sourceFlag);
        return (
          <Tag
            icon={icon}
            style={{
              background: `${color}15`,
              color: color,
              border: 'none',
              fontSize: 11,
            }}
          >
            {label}
          </Tag>
        );
      },
    }] : []),
    ...(!isGlobal ? [{
      title: 'Severity',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: (severity) => {
        const { bg, color } = getSeverityColor(severity);
        return (
          <Tag style={{
            background: bg,
            color: color,
            border: 'none',
            fontWeight: 500,
            fontSize: 11,
          }}>
            {severity?.toUpperCase()}
          </Tag>
        );
      },
    }] : []),
    ...(!isGlobal ? [{
      title: 'Threat Name',
      dataIndex: 'threat_id_name',
      key: 'threat_id_name',
      render: (text) => <Text style={{ color: 'var(--text-primary)' }}>{text || 'Unknown'}</Text>,
    }] : []),
    // Conditionally Render Source IP or Domain based on filter
    ...(filter !== 'gdomain' ? [{
      title: 'Source IP',
      dataIndex: 'source_ip',
      key: 'source_ip',
      width: 140,
      render: (text) => (
        <Text style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: 12 }}>{text}</Text>
      ),
    }] : []),
    ...(filter === 'gdomain' ? [{
      title: 'Malicious Domain',
      dataIndex: 'malicious_domain',
      key: 'malicious_domain',
      width: 180,
      render: (text) => (
        <Text style={{ color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: 12 }}>{text || '-'}</Text>
      ),
    }] : []),
    ...(!isGlobal ? [{
      title: 'Country',
      dataIndex: 'source_country',
      key: 'source_country',
      width: 100,
      render: (text) => <Text style={{ color: '#8b949e' }}>{text || 'Unknown'}</Text>,
    }] : []),
    ...(!isGlobal ? [{
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      width: 90,
      render: (text) => (
        <Tag style={{
          background: 'rgba(88, 166, 255, 0.1)',
          color: '#58a6ff',
          border: 'none',
        }}>
          {text}
        </Tag>
      ),
    }] : []),
    // Count only for Local
    ...(filter === 'local' ? [{
      title: 'Count',
      dataIndex: 'count',
      key: 'count',
      width: 60,
      render: (count) => <Text strong style={{ color: 'var(--text-primary)' }}>{count}</Text>,
    }] : []),
    {
      title: '',
      key: 'action',
      width: 60,
      render: (_, record) => (
        <Tooltip title="Report as False Positive">
          <Button
            type="text"
            size="small"
            danger
            icon={<FlagOutlined />}
            onClick={() => handleReportClick(record)}
          />
        </Tooltip>
      )
    }
  ];

  return (
    <div className="fade-in">
      <Card
        title="Threat Logs"
        extra={
          <Space>
            <Input.Search
              placeholder="Search IP or Threat Name"
              allowClear
              onSearch={(value) => setSearchText(value)}
              style={{ width: 250 }}
            />
            <Radio.Group
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              optionType="button"
              buttonStyle="solid"
              size="small"
            >
              <Radio.Button value="all">All</Radio.Button>
              <Radio.Button value="local">
                <DesktopOutlined /> Local
              </Radio.Button>
              <Radio.Button value="gip">
                <GlobalOutlined /> GIP
              </Radio.Button>
              <Radio.Button value="gdomain">
                <CloudOutlined /> GDomain
              </Radio.Button>
            </Radio.Group>
            <Button
              icon={<ReloadOutlined />}
              onClick={() => fetchLogs()}
              loading={loading}
            >
              Refresh
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={logs}
          rowKey="id"
          loading={loading}
          pagination={{
            defaultPageSize: 50,
            showSizeChanger: true,
            pageSizeOptions: ['50', '100', '200', '500'],
            showTotal: (total) => `Total: ${total} logs`,
          }}
          size="middle"
        />

        <Modal
          title="Report False Positive"
          open={isModalVisible}
          onOk={handleSubmitReport}
          onCancel={() => setIsModalVisible(false)}
          confirmLoading={submitting}
          okText="Submit Report"
        >
          <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
            <Form.Item label="IOC Value">
              <Input
                value={selectedLog?.source_ip}
                disabled
                style={{ fontFamily: 'monospace' }}
              />
            </Form.Item>
            <Form.Item
              name="reason"
              label="Reason"
              rules={[
                { required: true, message: 'Please provide a reason' },
                { min: 20, message: 'Reason must be at least 20 characters' }
              ]}
            >
              <Input.TextArea
                rows={4}
                placeholder="Explain why this is a false positive..."
              />
            </Form.Item>
          </Form>
        </Modal>
      </Card>
    </div>
  );
}

export default ThreatLogs;
