import React from 'react';
import { Alert } from 'antd';

const AlertCard = ({ type = 'info', message, description, onClose }) => {
    return (
        <Alert
            type={type}
            message={message}
            description={description}
            showIcon
            closable
            onClose={onClose}
            style={{
                marginBottom: 16,
                borderRadius: 8,
            }}
        />
    );
};

export default AlertCard;
