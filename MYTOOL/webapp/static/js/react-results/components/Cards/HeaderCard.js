// HeaderCard Component - Property header with address, status, and actions
const HeaderCard = ({ propertyOverview, onAnalyze, onSave, onDownloadPDF }) => {
    const { createElement: h } = React;
    const [imageIndex, setImageIndex] = React.useState(0);

    const handlePrevImage = () => {
        setImageIndex(prev => prev > 0 ? prev - 1 : propertyOverview.images.length - 1);
    };

    const handleNextImage = () => {
        setImageIndex(prev => prev < propertyOverview.images.length - 1 ? prev + 1 : 0);
    };

    return h('div', { className: 'investment-card header-card' },
        h('div', { className: 'flex flex-col lg:flex-row gap-6 p-6' },
            // Left side - Property info
            h('div', { className: 'flex-1' },
                // Address and Status
                h('div', { className: 'flex items-start justify-between mb-4' },
                    h('div', null,
                        h('h1', { className: 'text-3xl font-bold text-gray-900 mb-2' },
                            propertyOverview.address
                        ),
                        h('p', { className: 'text-lg text-gray-600' },
                            `${propertyOverview.city}, ${propertyOverview.state} ${propertyOverview.zipCode}`
                        )
                    ),
                    h('div', { className: 'flex gap-2' },
                        h('span', { 
                            className: `status-tag ${window.CalculationUtils.getStatusTagClass(propertyOverview.status)}` 
                        }, propertyOverview.status),
                        propertyOverview.daysOnMarket > 0 && h('span', { 
                            className: 'status-tag status-pending' 
                        }, `${propertyOverview.daysOnMarket} DOM`)
                    )
                ),

                // Property details grid
                h('div', { className: 'grid grid-cols-2 md:grid-cols-4 gap-4 mb-6' },
                    h('div', { className: 'text-center p-3 bg-gray-50 rounded-lg' },
                        h('div', { className: 'text-2xl font-bold text-gray-900' }, propertyOverview.beds),
                        h('div', { className: 'text-sm text-gray-600' }, 'Bedrooms')
                    ),
                    h('div', { className: 'text-center p-3 bg-gray-50 rounded-lg' },
                        h('div', { className: 'text-2xl font-bold text-gray-900' }, propertyOverview.baths),
                        h('div', { className: 'text-sm text-gray-600' }, 'Bathrooms')
                    ),
                    h('div', { className: 'text-center p-3 bg-gray-50 rounded-lg' },
                        h('div', { className: 'text-2xl font-bold text-gray-900' }, 
                            window.CalculationUtils.formatNumber(propertyOverview.sqft)
                        ),
                        h('div', { className: 'text-sm text-gray-600' }, 'Sq Ft')
                    ),
                    h('div', { className: 'text-center p-3 bg-gray-50 rounded-lg' },
                        h('div', { className: 'text-2xl font-bold text-gray-900' }, propertyOverview.yearBuilt),
                        h('div', { className: 'text-sm text-gray-600' }, 'Year Built')
                    )
                ),

                // Action buttons
                h('div', { className: 'flex flex-wrap gap-3' },
                    h('button', {
                        className: 'action-button action-primary',
                        onClick: onAnalyze
                    },
                        h('i', { className: 'fas fa-chart-line' }),
                        'Re-Analyze'
                    ),
                    h('button', {
                        className: 'action-button action-secondary',
                        onClick: onSave
                    },
                        h('i', { className: 'fas fa-bookmark' }),
                        'Save Property'
                    ),
                    h('button', {
                        className: 'action-button action-outline',
                        onClick: onDownloadPDF
                    },
                        h('i', { className: 'fas fa-file-pdf' }),
                        'Download PDF'
                    )
                )
            ),

            // Right side - Image carousel
            propertyOverview.images && propertyOverview.images.length > 0 && h('div', { className: 'lg:w-96' },
                h('div', { className: 'relative' },
                    // Main image
                    h('img', {
                        src: propertyOverview.images[imageIndex] || '/static/img/no-image.jpg',
                        alt: 'Property Image',
                        className: 'w-full h-64 object-cover rounded-lg'
                    }),
                    
                    // Navigation arrows
                    propertyOverview.images.length > 1 && [
                        h('button', {
                            key: 'prev',
                            className: 'absolute left-2 top-1/2 transform -translate-y-1/2 bg-white/80 rounded-full p-2 hover:bg-white',
                            onClick: handlePrevImage
                        },
                            h('i', { className: 'fas fa-chevron-left text-gray-700' })
                        ),
                        h('button', {
                            key: 'next',
                            className: 'absolute right-2 top-1/2 transform -translate-y-1/2 bg-white/80 rounded-full p-2 hover:bg-white',
                            onClick: handleNextImage
                        },
                            h('i', { className: 'fas fa-chevron-right text-gray-700' })
                        )
                    ],
                    
                    // Image counter
                    propertyOverview.images.length > 1 && h('div', {
                        className: 'absolute bottom-2 right-2 bg-black/60 text-white px-2 py-1 rounded text-sm'
                    }, `${imageIndex + 1} / ${propertyOverview.images.length}`)
                ),

                // Thumbnail strip
                propertyOverview.images.length > 1 && h('div', { className: 'thumbnail-carousel mt-2' },
                    propertyOverview.images.map((img, idx) =>
                        h('div', {
                            key: idx,
                            className: `thumbnail ${idx === imageIndex ? 'border-primary' : ''}`,
                            onClick: () => setImageIndex(idx)
                        },
                            h('img', { src: img, alt: `Thumbnail ${idx + 1}` })
                        )
                    )
                )
            )
        )
    );
};

// Export
window.HeaderCard = HeaderCard; 