// Timezone conversion utility
// Converts UTC datetime to Istanbul time (UTC+3)

export const formatDateToIstanbul = (utcDateString) => {
    if (!utcDateString) return 'Never';

    try {
        const date = new Date(utcDateString);

        // Check if valid date
        if (isNaN(date.getTime())) return 'Invalid Date';

        // Force UTC interpretation if naive string
        let safeDate = date;
        if (typeof utcDateString === 'string' && !utcDateString.endsWith('Z') && !utcDateString.includes('+')) {
            safeDate = new Date(utcDateString + 'Z');
        }

        // Manual UTC+3 conversion
        // Add 3 hours in milliseconds
        const istanbulTime = new Date(safeDate.getTime() + (3 * 60 * 60 * 1000));

        // Format manually to DD.MM.YYYY HH:mm:ss
        const pad = (n) => n.toString().padStart(2, '0');

        const day = pad(istanbulTime.getUTCDate());
        const month = pad(istanbulTime.getUTCMonth() + 1);
        const year = istanbulTime.getUTCFullYear();
        const hours = pad(istanbulTime.getUTCHours());
        const minutes = pad(istanbulTime.getUTCMinutes());
        const seconds = pad(istanbulTime.getUTCSeconds());

        return `${day}.${month}.${year} ${hours}:${minutes}:${seconds}`;
    } catch (error) {
        console.error('Date formatting error:', error);
        return 'Invalid Date';
    }
};

export const formatRelativeTime = (utcDateString) => {
    if (!utcDateString) return 'Never';

    try {
        const date = new Date(utcDateString);
        if (isNaN(date.getTime())) return 'Invalid Date';

        const now = new Date();
        // Fark hesabı milisaniye cinsindendir, bu yüzden timezone farketmeksizin
        // "ne kadar zaman geçtiği" doğru hesaplanır.
        const diffMs = now - date;
        const diffSec = Math.floor(diffMs / 1000);

        if (diffSec < 0) return 'Az önce'; // Gelecek tarihli log hatası önlemi
        if (diffSec < 60) return `${diffSec} saniye önce`;

        const diffMin = Math.floor(diffSec / 60);
        if (diffMin < 60) return `${diffMin} dakika önce`;

        const diffHour = Math.floor(diffMin / 60);
        if (diffHour < 24) return `${diffHour} saat önce`;

        const diffDay = Math.floor(diffHour / 24);
        return `${diffDay} gün önce`;
    } catch (error) {
        return utcDateString;
    }
};

// Alias for consistency
export const formatDate = formatDateToIstanbul;

// Formats date as-is, without adding timezone offset (assumes input is already local/correct)
export const formatDateAsIs = (dateString) => {
    if (!dateString) return 'Never';
    try {
        const date = new Date(dateString);
        if (isNaN(date.getTime())) return 'Invalid Date';

        const pad = (n) => n.toString().padStart(2, '0');
        const day = pad(date.getDate());
        const month = pad(date.getMonth() + 1);
        const year = date.getFullYear();
        const hours = pad(date.getHours());
        const minutes = pad(date.getMinutes());
        const seconds = pad(date.getSeconds());

        return `${day}.${month}.${year} ${hours}:${minutes}:${seconds}`;
    } catch (error) {
        console.error('Date formatting error:', error);
        return 'Invalid Date';
    }
};