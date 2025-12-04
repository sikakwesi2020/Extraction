import React, { useState } from 'react';
import './App.css';

function App() {
    const [file, setFile] = useState(null);
    const [tocPageFrom, setTocPageFrom] = useState('');
    const [tocPageTo, setTocPageTo] = useState('');
    const [firstContentPage, setFirstContentPage] = useState('');
    const [titlePrefix, setTitlePrefix] = useState('');
    const [subtitlePrefix, setSubtitlePrefix] = useState('');
    const [message, setMessage] = useState('');
    const [error, setError] = useState('');

    const handleFileChange = (e) => {
        setFile(e.target.files[0]);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setMessage('');
        setError('');

        if (!file) {
            setError('Please select a PDF file.');
            return;
        }

        const formData = new FormData();
        formData.append('file', file);
        formData.append('toc_page_from', tocPageFrom);
        formData.append('toc_page_to', tocPageTo);
        formData.append('first_content_page', firstContentPage);
        formData.append('title_prefix', titlePrefix);
        formData.append('subtitle_prefix', subtitlePrefix);

        try {
            const response = await fetch('http://localhost:8000/process_pdf/', {
                method: 'POST',
                body: formData,
            });

            if (response.ok) {
                const data = await response.json();
                setMessage(`PDF processed successfully! JSON file: ${data.json_file}, PDF file: ${data.pdf_file}`);
            } else {
                const errorData = await response.json();
                setError(`Failed to process PDF: ${errorData.detail}`);
            }
        } catch (err) {
            setError(`An error occurred: ${err.message}`);
        }
    };

    return (
        <div className="App">
            <header className="App-header">
                <h1>PDF Content Extractor and Indexer</h1>
            </header>
            <main>
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>Select PDF Bill:</label>
                        <input type="file" accept="application/pdf" onChange={handleFileChange} />
                    </div>
                    <div className="form-group">
                        <label>Table of Contents (From Page):</label>
                        <input type="number" value={tocPageFrom} onChange={(e) => setTocPageFrom(e.target.value)} placeholder="e.g., 1" />
                    </div>
                    <div className="form-group">
                        <label>Table of Contents (To Page):</label>
                        <input type="number" value={tocPageTo} onChange={(e) => setTocPageTo(e.target.value)} placeholder="e.g., 5" />
                    </div>
                    <div className="form-group">
                        <label>First Content Page:</label>
                        <input type="number" value={firstContentPage} onChange={(e) => setFirstContentPage(e.target.value)} placeholder="e.g., 6" />
                    </div>
                    <div className="form-group">
                        <label>Title Prefix:</label>
                        <input type="text" value={titlePrefix} onChange={(e) => setTitlePrefix(e.target.value)} placeholder="e.g., 'SECTION'" />
                    </div>
                    <div className="form-group">
                        <label>Subtitle Prefix:</label>
                        <input type="text" value={subtitlePrefix} onChange={(e) => setSubtitlePrefix(e.target.value)} placeholder="e.g., 'SUBSECTION'" />
                    </div>
                    <button type="submit">Process PDF</button>
                </form>
                {message && <p className="success-message">{message}</p>}
                {error && <p className="error-message">{error}</p>}
            </main>
        </div>
    );
}

export default App;
