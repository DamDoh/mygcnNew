import React from "react";
import { useTranslation } from "react-i18next";
import { languages } from "../../i18n";
import { CountryFlag } from "../ui/CountryFlag";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "../ui/dropdown-menu";
import { Button } from "../ui/button";
import { MagnifyingGlass, Check } from "@phosphor-icons/react";

export const LanguageSelector = ({ variant = "default" }) => {
  const { i18n, t } = useTranslation();
  const currentLanguage =
    languages.find((lang) => lang.code === i18n.language) || languages[0];
  const [searchQuery, setSearchQuery] = React.useState("");

  const changeLanguage = (langCode) => {
    i18n.changeLanguage(langCode);
    setSearchQuery("");
  };

  // Filter languages based on search query
  const filteredLanguages = searchQuery
    ? languages.filter(
        (lang) =>
          lang.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
          lang.nativeName.toLowerCase().includes(searchQuery.toLowerCase()) ||
          lang.code.toLowerCase().includes(searchQuery.toLowerCase()),
      )
    : languages;

  if (variant === "settings") {
    return (
      <div className="h-full flex flex-col">
        <label className="flex-shrink-0 text-sm font-medium text-slate-700 mb-2 sm:mb-3">
          {t("settings.language")}
        </label>
        <div className="flex-1 overflow-y-auto -mx-1 px-1">
          <div className="grid grid-cols-1 xs:grid-cols-2 sm:grid-cols-3 gap-2 content-start">
            {languages.map((lang) => (
              <button
                key={lang.code}
                onClick={() => changeLanguage(lang.code)}
                className={`flex items-center gap-2 px-3 py-2.5 rounded-lg border text-left transition-all ${
                  i18n.language === lang.code
                    ? "border-[var(--gcn-brand-primary)] bg-[var(--gcn-brand-primary)]/5 text-[var(--gcn-brand-primary)]"
                    : "border-slate-200 hover:border-slate-300 text-slate-700"
                }`}
                data-testid={`lang-option-${lang.code}`}
              >
                <CountryFlag languageCode={lang.code} size="sm" />
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-medium truncate">
                    {lang.nativeName}
                  </div>
                  <div className="text-xs text-slate-500 truncate">
                    {lang.name}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="relative flex items-center justify-center"
          data-testid="language-selector"
          title={currentLanguage.nativeName}
        >
          <CountryFlag languageCode={currentLanguage.code} size="lg" />
        </Button>
      </DropdownMenuTrigger>
       <DropdownMenuContent
         align="end"
         className="w-64 max-h-[80vh] overflow-y-auto"
       >
        {/* Search Input */}
        <div className="p-2">
          <div className="relative">
            <MagnifyingGlass
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              placeholder={t("common.searchLanguages")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--gcn-brand-primary)] focus:border-transparent"
            />
          </div>
        </div>
        <div className="px-2 py-1.5 text-xs font-medium text-slate-500 uppercase tracking-wider">
          {t("nav.language")}
        </div>
        {filteredLanguages.map((lang) => (
          <DropdownMenuItem
            key={lang.code}
            onClick={() => changeLanguage(lang.code)}
            className={`flex items-center gap-2 cursor-pointer ${
              i18n.language === lang.code ? "bg-slate-100" : ""
            }`}
            data-testid={`lang-dropdown-${lang.code}`}
          >
            <CountryFlag languageCode={lang.code} size="sm" />
            <div className="flex-1 min-w-0">
              <div className="text-sm font-medium">{lang.nativeName}</div>
              <div className="text-xs text-slate-500">{lang.name}</div>
            </div>
            {i18n.language === lang.code && (
              <Check
                size={16}
                weight="bold"
                className="text-[var(--gcn-brand-primary)]"
              />
            )}
          </DropdownMenuItem>
        ))}
        {filteredLanguages.length === 0 && (
          <div className="px-4 py-8 text-center text-slate-500 text-sm">
            No languages found
          </div>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
};

export default LanguageSelector;
