import React from 'react';
import { useTranslation } from 'react-i18next';
import { RTLContainer, RTLText, RTLFlex, RTLIcon, RTLButton, RTLInput } from '../ui/rtl';

/**
 * RTL Testing Component - Use this to verify RTL functionality
 * Access via /rtl-test route or add to your development tools
 */
const RTLTest = () => {
  const { t, i18n } = useTranslation();

  const testItems = [
    'Navigation & Logo',
    'Forms & Inputs',
    'Buttons & Actions',
    'Cards & Layout',
    'Typography & Text',
    'Icons & Badges',
    'Lists & Tables',
    'Modals & Dialogs'
  ];

  const changeLanguage = (lang) => {
    i18n.changeLanguage(lang);
  };

  return (
    <RTLContainer className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <RTLText className="text-3xl font-bold text-gray-900 mb-8">
          RTL Support Test Suite
        </RTLText>

        {/* Language Switcher */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Language Switcher</h3>
          <div className="flex flex-wrap gap-2">
            {['en', 'ar', 'he', 'fr', 'es', 'de'].map((lang) => (
              <button
                key={lang}
                onClick={() => changeLanguage(lang)}
                className={`px-4 py-2 rounded ${
                  i18n.language === lang
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                {lang.toUpperCase()}
              </button>
            ))}
          </div>
          <p className="mt-2 text-sm text-gray-600">
            Current language: <strong>{i18n.language}</strong>
          </p>
        </div>

        {/* Logo Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Logo & Branding</h3>
          <div className="flex items-center gap-4 p-4 bg-gray-50 rounded">
            <div className="w-12 h-12 bg-blue-500 rounded flex items-center justify-center">
              <span className="text-white font-bold text-xl">
                {t('brand.logoText')}
              </span>
            </div>
            <div>
              <div className="text-xl font-bold">{t('brand.fullName')}</div>
              <div className="text-sm text-gray-600">{t('brand.fullNameLong')}</div>
            </div>
          </div>
        </div>

        {/* Text Alignment Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Text Alignment</h3>
          <RTLText className="mb-2">
            This text should align according to the language direction.
          </RTLText>
          <RTLText className="mb-2 text-right">
            This text is explicitly right-aligned.
          </RTLText>
          <RTLText className="text-center">
            This text is center-aligned regardless of language.
          </RTLText>
        </div>

        {/* Flex Direction Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Flex Direction</h3>
          <RTLFlex className="gap-4 p-4 bg-gray-50 rounded">
            <div className="w-8 h-8 bg-red-500 rounded"></div>
            <div className="w-8 h-8 bg-blue-500 rounded"></div>
            <div className="w-8 h-8 bg-green-500 rounded"></div>
            <div className="flex-1 text-center">Auto-reversing flex direction</div>
          </RTLFlex>
        </div>

        {/* Button Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Buttons with Icons</h3>
          <div className="flex gap-4 flex-wrap">
            <RTLButton
              className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600"
              icon={<span>←</span>}
              iconPosition="auto"
            >
              Auto Icon Position
            </RTLButton>
            <RTLButton
              className="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600"
              icon={<span>✓</span>}
            >
              Left Icon
            </RTLButton>
            <RTLButton
              className="px-4 py-2 bg-purple-500 text-white rounded hover:bg-purple-600"
              icon={<span>→</span>}
              iconPosition="right"
            >
              Right Icon
            </RTLButton>
          </div>
        </div>

        {/* Input Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Form Inputs</h3>
          <div className="space-y-4">
            <RTLInput
              placeholder="Auto-positioned search input"
              icon={<span>🔍</span>}
              iconPosition="auto"
            />
            <RTLInput
              placeholder="Left icon input"
              icon={<span>📧</span>}
            />
            <RTLInput
              placeholder="Right icon input"
              icon={<span>🔒</span>}
              iconPosition="right"
            />
          </div>
        </div>

        {/* Card Layout Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Card Layout</h3>
          <div className="grid md:grid-cols-2 gap-4">
            <RTLContainer className="p-4 border border-gray-200 rounded">
              <div className="flex justify-between items-center mb-2">
                <RTLText className="font-semibold">Card Title</RTLText>
                <span className="text-gray-500">Status</span>
              </div>
              <RTLText className="text-sm text-gray-600 mb-3">
                Card content that should align properly in both LTR and RTL layouts.
              </RTLText>
              <RTLFlex className="gap-2">
                <button className="px-3 py-1 bg-blue-500 text-white text-sm rounded">
                  Action 1
                </button>
                <button className="px-3 py-1 bg-gray-500 text-white text-sm rounded">
                  Action 2
                </button>
              </RTLFlex>
            </RTLContainer>

            <RTLContainer className="p-4 border border-gray-200 rounded">
              <div className="flex justify-between items-center mb-2">
                <RTLText className="font-semibold">عنوان البطاقة</RTLText>
                <span className="text-gray-500">الحالة</span>
              </div>
              <RTLText className="text-sm text-gray-600 mb-3">
                محتوى البطاقة الذي يجب أن يتم محاذاته بشكل صحيح في كلا من التخطيطات LTR و RTL.
              </RTLText>
              <RTLFlex className="gap-2">
                <button className="px-3 py-1 bg-green-500 text-white text-sm rounded">
                  الإجراء 1
                </button>
                <button className="px-3 py-1 bg-red-500 text-white text-sm rounded">
                  الإجراء 2
                </button>
              </RTLFlex>
            </RTLContainer>
          </div>
        </div>

        {/* List Test */}
        <div className="mb-8 p-4 bg-white rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-4">Lists & Navigation</h3>
          <RTLContainer>
            <ul className="space-y-2">
              {testItems.map((item, index) => (
                <li key={index} className="flex items-center gap-3 p-2 hover:bg-gray-50 rounded">
                  <RTLIcon position="auto">
                    <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                  </RTLIcon>
                  <RTLText>{item}</RTLText>
                </li>
              ))}
            </ul>
          </RTLContainer>
        </div>

        {/* Test Results */}
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <h3 className="text-lg font-semibold text-blue-900 mb-2">RTL Test Results</h3>
          <div className="grid md:grid-cols-2 gap-4 text-sm">
            <div>
              <strong>Current Language:</strong> {i18n.language}
            </div>
            <div>
              <strong>Direction:</strong> {i18n.language === 'ar' || i18n.language === 'he' ? 'RTL' : 'LTR'}
            </div>
            <div>
              <strong>Document Direction:</strong>
              <span className="ml-2 font-mono">
                {typeof document !== 'undefined' ? document.documentElement.dir : 'N/A'}
              </span>
            </div>
            <div>
              <strong>RTL Class Applied:</strong>
              <span className="ml-2 font-mono">
                {typeof document !== 'undefined' && document.documentElement.classList.contains('rtl') ? 'Yes' : 'No'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </RTLContainer>
  );
};

export default RTLTest;