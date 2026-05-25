import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useAuth } from "../../../context/AuthContext";
import { profileAPI } from "../../../lib/api";
import { SECTORS } from "../../../lib/utils";
import { UserAvatar } from "../../common/UserAvatar";
import { Button } from "../../ui/button";
import { Input } from "../../ui/input";
import { Textarea } from "../../ui/textarea";
import { Label } from "../../ui/label";
import { Progress } from "../../ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../../ui/select";
import { toast } from "sonner";
import {
  User,
  Briefcase,
  MapPin,
  Globe,
  LinkedinLogo,
  PencilSimple,
  Check,
  Camera,
  X,
  GraduationCap,
  Buildings,
  Trophy,
  ChatCircle,
  Plus,
} from "@phosphor-icons/react";

const API_URL = process.env.REACT_APP_BACKEND_URL;

const ProfileTabPanel = ({ formData, setFormData }) => {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const { user, updateUser } = useAuth();
  const [loading, setLoading] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [uploadingCover, setUploadingCover] = useState(false);
  const avatarInputRef = useRef(null);
  const coverInputRef = useRef(null);

  const [newExpertise, setNewExpertise] = useState("");
  const [newLanguage, setNewLanguage] = useState("");
  const [avatarPreview, setAvatarPreview] = useState(null);
  const [coverPreview, setCoverPreview] = useState(null);

  // Set initial avatar/cover previews from user's stored images
  useEffect(() => {
    if (user?.avatar_storage_path && !avatarPreview) {
      setAvatarPreview(
        `${API_URL}/api/profiles/${user.id}/avatar?t=${Date.now()}`,
      );
    }
    if (user?.cover_storage_path && !coverPreview) {
      setCoverPreview(
        `${API_URL}/api/profiles/${user.id}/cover?t=${Date.now()}`,
      );
    }
  }, [user, avatarPreview, coverPreview]);

  const handleAvatarUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (
      !["image/jpeg", "image/png", "image/webp", "image/gif"].includes(
        file.type,
      )
    ) {
      toast.error(t("toast.invalidImage"));
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast.error(t("toast.image_must_be_less_than_5mb"));
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => setAvatarPreview(e.target.result);
    reader.readAsDataURL(file);

    setUploadingAvatar(true);
    try {
      const formDataObj = new FormData();
      formDataObj.append("file", file);

      const response = await profileAPI.uploadAvatar(user.id, formDataObj);
      toast.success(t("toast.profilePhotoUpdated"));

      const updatedUser = await profileAPI.get(user.id);
      updateUser(updatedUser.data);
    } catch (error) {
      toast.error(
        error.response?.data?.detail || t("toast.failed_to_upload_photo"),
      );
      setAvatarPreview(null);
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleCoverUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      toast.error("Please upload a valid image (JPEG, PNG, or WebP)");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      toast.error(t("toast.image_must_be_less_than_5mb"));
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => setCoverPreview(e.target.result);
    reader.readAsDataURL(file);

    setUploadingCover(true);
    try {
      const formDataObj = new FormData();
      formDataObj.append("file", file);

      const response = await profileAPI.uploadCover(user.id, formDataObj);
      toast.success(t("toast.coverPhotoUpdated"));

      const updatedUser = await profileAPI.get(user.id);
      updateUser(updatedUser.data);
    } catch (error) {
      toast.error(
        error.response?.data?.detail || t("toast.failed_to_upload_cover"),
      );
      setCoverPreview(null);
    } finally {
      setUploadingCover(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      const response = await profileAPI.update(user.id, formData);
      updateUser(response.data);
      toast.success(t("toast.profileUpdated"));
      navigate(`/profile/${user.id}`);
    } catch (error) {
      toast.error(
        error.response?.data?.detail || t("toast.failed_to_update_profile"),
      );
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const addExpertise = () => {
    if (
      newExpertise.trim() &&
      !formData.expertise.includes(newExpertise.trim())
    ) {
      setFormData((prev) => ({
        ...prev,
        expertise: [...prev.expertise, newExpertise.trim()],
      }));
      setNewExpertise("");
    }
  };

  const removeExpertise = (item) => {
    setFormData((prev) => ({
      ...prev,
      expertise: prev.expertise.filter((e) => e !== item),
    }));
  };

  const addLanguage = () => {
    if (
      newLanguage.trim() &&
      !formData.languages.includes(newLanguage.trim())
    ) {
      setFormData((prev) => ({
        ...prev,
        languages: [...prev.languages, newLanguage.trim()],
      }));
      setNewLanguage("");
    }
  };

  const removeLanguage = (item) => {
    setFormData((prev) => ({
      ...prev,
      languages: prev.languages.filter((l) => l !== item),
    }));
  };

  // Calculate profile completeness
  const calculateCompleteness = () => {
    let score = 30; // Base
    if (formData.headline) score += 10;
    if (formData.bio && formData.bio.length > 50) score += 15;
    if (avatarPreview || formData.avatar_url) score += 10;
    if (coverPreview || formData.cover_url) score += 5;
    if (formData.linkedin_url) score += 10;
    if (formData.organization) score += 5;
    if (formData.expertise.length > 0) score += 10;
    if (formData.country && formData.city) score += 5;
    return Math.min(score, 100);
  };

  const completeness = calculateCompleteness();

  return (
    <div className="flex flex-col min-h-0">
      {/* Profile Completeness Banner */}
      <div
        className="flex-shrink-0 px-4 sm:px-6 pt-3 sm:pt-4 pb-2 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-amber-50/30"
        data-testid="profile-completeness-banner"
      >
        <div className="flex items-center justify-between mb-1">
          <span className="text-xs font-medium text-slate-700">
            Profile Completeness
          </span>
          <span
            className="text-xs font-bold text-[var(--gcn-brand-primary)]"
            data-testid="profile-completeness-value"
          >
            {completeness}%
          </span>
        </div>
        <Progress value={completeness} className="h-1.5" />
        {completeness < 100 && (
          <p className="text-xs text-slate-500 mt-1">
            Complete your profile to increase visibility and build trust with
            other leaders
          </p>
        )}
      </div>

      <form
        onSubmit={handleSubmit}
        className="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pb-4 space-y-5"
        data-testid="profile-form"
      >
        {/* Cover Photo Section */}
        <div>
          <Label className="text-base font-semibold mb-3 block">
            {t("settings.coverPhoto")}
          </Label>
          <div
            className="relative h-48 rounded-xl overflow-hidden cursor-pointer group"
            onClick={() => coverInputRef.current?.click()}
          >
            {coverPreview ? (
              <img
                src={coverPreview}
                alt={t("settings.coverPhotoAlt")}
                className="w-full h-full object-cover"
                data-testid="profile-cover-img"
              />
            ) : formData.cover_url ? (
              <img
                src={`${API_URL}/api/profiles/${user.id}/cover`}
                alt={t("settings.coverPhotoAlt")}
                className="w-full h-full object-cover"
                data-testid="profile-cover-img"
              />
            ) : (
              <div
                className="w-full h-full"
                style={{
                  backgroundColor: SECTORS[formData.sector]?.color || "#0F2C59",
                  backgroundImage:
                    "linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(0,0,0,0.2) 100%)",
                }}
              />
            )}
            <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
              {uploadingCover ? (
                <div className="w-8 h-8 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <div className="text-white text-center">
                  <Camera size={32} className="mx-auto mb-2" />
                  <span className="text-sm">
                    {t("settings.changeCoverPhoto")}
                  </span>
                </div>
              )}
            </div>
          </div>
          <input
            ref={coverInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="hidden"
            onChange={handleCoverUpload}
          />
          <p className="text-xs text-slate-500 mt-2">
            {t("settings.coverPhotoRecommendation")}
          </p>
        </div>

        {/* Avatar Section */}
        <div className="flex items-start gap-4 sm:gap-6">
          <div
            className="relative cursor-pointer group flex-shrink-0"
            onClick={() => avatarInputRef.current?.click()}
          >
            <div className="w-20 h-20 sm:w-28 sm:h-28 rounded-2xl overflow-hidden border-4 border-white shadow-lg">
              {avatarPreview ? (
                <img
                  src={avatarPreview}
                  alt="Avatar"
                  className="w-full h-full object-cover"
                  data-testid="profile-avatar-img"
                />
              ) : formData.avatar_url ? (
                <img
                  src={`${API_URL}/api/profiles/${user.id}/avatar`}
                  alt="Avatar"
                  className="w-full h-full object-cover"
                  data-testid="profile-avatar-img"
                />
              ) : (
                <UserAvatar
                  user={{ ...user, avatar_url: formData.avatar_url }}
                  size="xl"
                />
              )}
            </div>
            <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity rounded-2xl flex items-center justify-center">
              {uploadingAvatar ? (
                <div className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <Camera size={24} className="text-white" />
              )}
            </div>
            <input
              ref={avatarInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              className="hidden"
              onChange={handleAvatarUpload}
            />
          </div>
          <div className="flex-1 pt-2">
            <h3 className="font-semibold text-slate-900">Profile Photo</h3>
            <p className="text-sm text-slate-500 mt-1">
              Click the photo to upload a new one. Square images work best.
            </p>
            <p className="text-xs text-slate-400 mt-2">
              {t("settings.maxPhotoSize")}
            </p>
          </div>
        </div>

        {/* Basic Info */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2 border-b border-slate-100 pb-3">
            <User size={20} className="text-[var(--gcn-brand-primary)]" />
            {t("settings.basicInfo")}
          </h3>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <Label htmlFor="full_name">{t("forms.fullName")} *</Label>
              <Input
                id="full_name"
                placeholder={t("settings.yourFullName")}
                className="mt-1.5"
                value={formData.full_name}
                onChange={(e) => handleChange("full_name", e.target.value)}
                required
                data-testid="settings-full-name"
              />
            </div>

            <div>
              <Label htmlFor="sector">{t("forms.sector")} *</Label>
              <Select
                value={formData.sector}
                onValueChange={(v) => handleChange("sector", v)}
              >
                <SelectTrigger className="mt-1.5" data-testid="settings-sector">
                  <SelectValue placeholder={t("settings.selectSector")} />
                </SelectTrigger>
                <SelectContent>
                  {Object.entries(SECTORS).map(([key, info]) => (
                    <SelectItem key={key} value={key}>
                      <div className="flex items-center gap-2">
                        <div
                          className="w-3 h-3 rounded-full"
                          style={{ backgroundColor: info.color }}
                        />
                        {t(`sectors.${key}.name`, { defaultValue: info.name })}
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div>
            <Label htmlFor="headline">{t("forms.headline")} *</Label>
            <Input
              id="headline"
              placeholder={t("settings.headlinePlaceholder")}
              className="mt-1.5"
              value={formData.headline}
              onChange={(e) => handleChange("headline", e.target.value)}
              data-testid="settings-headline"
            />
            <p className="text-xs text-slate-500 mt-1">
              {t("settings.headlineHint")}
            </p>
          </div>

          <div>
            <Label htmlFor="bio">{t("forms.bio")}</Label>
            <Textarea
              id="bio"
              placeholder={t("settings.bioPlaceholder")}
              className="mt-1.5 min-h-[150px]"
              value={formData.bio}
              onChange={(e) => handleChange("bio", e.target.value)}
              maxLength={2000}
              data-testid="settings-bio"
            />
            <p className="text-xs text-slate-500 mt-1">
              {formData.bio.length}/2000 characters
            </p>
          </div>
        </div>

        {/* Professional Details */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2 border-b border-slate-100 pb-3">
            <Briefcase size={20} className="text-[var(--gcn-brand-primary)]" />
            {t("settings.professionalDetails")}
          </h3>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <Label htmlFor="organization">{t("forms.organization")}</Label>
              <div className="mt-1.5 relative">
                <Buildings
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <Input
                  id="organization"
                  placeholder={t("settings.orgPlaceholder")}
                  className="pl-10"
                  value={formData.organization}
                  onChange={(e) => handleChange("organization", e.target.value)}
                />
              </div>
            </div>

            <div>
              <Label htmlFor="position">{t("forms.position")}</Label>
              <div className="mt-1.5 relative">
                <Briefcase
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <Input
                  id="position"
                  placeholder={t("settings.titlePositionPlaceholder")}
                  className="pl-10"
                  value={formData.position}
                  onChange={(e) => handleChange("position", e.target.value)}
                />
              </div>
            </div>
          </div>

          <div>
            <Label htmlFor="education">{t("forms.education")}</Label>
            <div className="mt-1.5 relative">
              <GraduationCap
                size={18}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              />
              <Input
                id="education"
                placeholder={t("settings.educationPlaceholder")}
                className="pl-10"
                value={formData.education}
                onChange={(e) => handleChange("education", e.target.value)}
              />
            </div>
          </div>

          {/* Expertise Tags */}
          <div>
            <Label>{t("forms.expertise")}</Label>
            <div className="mt-1.5 flex flex-wrap gap-2 mb-2">
              {formData.expertise.map((item, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1 px-3 py-1.5 bg-[var(--gcn-brand-primary)]/10 text-[var(--gcn-brand-primary)] rounded-full text-sm"
                >
                  {item}
                  <button
                    type="button"
                    onClick={() => removeExpertise(item)}
                    className="hover:bg-[var(--gcn-brand-primary)]/20 rounded-full p-0.5"
                  >
                    <X size={14} />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                placeholder={t("settings.addExpertise")}
                value={newExpertise}
                onChange={(e) => setNewExpertise(e.target.value)}
                onKeyPress={(e) =>
                  e.key === "Enter" && (e.preventDefault(), addExpertise())
                }
              />
              <Button
                type="button"
                variant="outline"
                onClick={addExpertise}
                data-testid="profile-add-expertise"
              >
                <Plus size={18} />
              </Button>
            </div>
          </div>

          {/* Languages */}
          <div>
            <Label>{t("forms.languages")}</Label>
            <div className="mt-1.5 flex flex-wrap gap-2 mb-2">
              {formData.languages.map((item, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1 px-3 py-1.5 bg-amber-100 text-amber-800 rounded-full text-sm"
                >
                  {item}
                  <button
                    type="button"
                    onClick={() => removeLanguage(item)}
                    className="hover:bg-amber-200 rounded-full p-0.5"
                  >
                    <X size={14} />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                placeholder={t("settings.addLanguage")}
                value={newLanguage}
                onChange={(e) => setNewLanguage(e.target.value)}
                onKeyPress={(e) =>
                  e.key === "Enter" && (e.preventDefault(), addLanguage())
                }
              />
              <Button
                type="button"
                variant="outline"
                onClick={addLanguage}
                data-testid="profile-add-language"
              >
                <Plus size={18} />
              </Button>
            </div>
          </div>

          <div>
            <Label htmlFor="achievements">{t("forms.achievements")}</Label>
            <Textarea
              id="achievements"
              placeholder={t("settings.achievementsPlaceholder")}
              className="mt-1.5 min-h-[100px]"
              value={formData.achievements}
              onChange={(e) => handleChange("achievements", e.target.value)}
            />
          </div>
        </div>

        {/* Location */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2 border-b border-slate-100 pb-3">
            <MapPin size={20} className="text-[var(--gcn-brand-primary)]" />
            {t("settings.location")}
          </h3>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <Label htmlFor="country">{t("forms.country")}</Label>
              <Input
                id="country"
                placeholder={t("settings.countryPlaceholder")}
                className="mt-1.5"
                value={formData.country}
                onChange={(e) => handleChange("country", e.target.value)}
                data-testid="settings-country"
              />
            </div>

            <div>
              <Label htmlFor="city">{t("forms.city")}</Label>
              <Input
                id="city"
                placeholder={t("settings.cityPlaceholder")}
                className="mt-1.5"
                value={formData.city}
                onChange={(e) => handleChange("city", e.target.value)}
                data-testid="settings-city"
              />
            </div>
          </div>
        </div>

        {/* Links */}
        <div className="space-y-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2 border-b border-slate-100 pb-3">
            <Globe size={20} className="text-[var(--gcn-brand-primary)]" />
            {t("settings.links")}
          </h3>

          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <Label htmlFor="linkedin_url">
                {t("common.linkedInProfile")}
              </Label>
              <div className="mt-1.5 relative">
                <LinkedinLogo
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <Input
                  id="linkedin_url"
                  placeholder={t("settings.linkedInPlaceholder")}
                  className="pl-10"
                  value={formData.linkedin_url}
                  onChange={(e) => handleChange("linkedin_url", e.target.value)}
                  data-testid="settings-linkedin"
                />
              </div>
            </div>

            <div>
              <Label htmlFor="website_url">{t("common.personalWebsite")}</Label>
              <div className="mt-1.5 relative">
                <Globe
                  size={18}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <Input
                  id="website_url"
                  placeholder={t("settings.websitePlaceholder")}
                  className="pl-10"
                  value={formData.website_url}
                  onChange={(e) => handleChange("website_url", e.target.value)}
                  data-testid="settings-website"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Submit */}
        <div className="flex flex-col sm:flex-row sm:justify-end gap-3 sm:gap-4 pt-6 border-t border-slate-100">
          <Button
            type="button"
            variant="outline"
            onClick={() => window.history.back()}
            className="w-full sm:w-auto order-2 sm:order-1"
            data-testid="settings-cancel"
          >
            <X size={18} className="mr-2" />
            {t("common.cancel")}
          </Button>
          <Button
            type="submit"
            className="btn-gold w-full sm:w-auto sm:min-w-[140px] order-1 sm:order-2"
            disabled={loading}
            data-testid="settings-save"
          >
            {loading ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
                Saving...
              </>
            ) : (
              <>
                <Check size={18} className="mr-2" />
                Save Changes
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default ProfileTabPanel;
