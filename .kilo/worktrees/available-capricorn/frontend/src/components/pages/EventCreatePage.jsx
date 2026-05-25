import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { eventsAPI, ticketsAPI } from '../../lib/api';
import { SECTORS, METRICS } from '../../lib/utils';
import { Navigation } from '../common/Navigation';
import { SectorBadge, SectorSelector } from '../common/SectorBadge';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { Label } from '../ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../ui/select';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Calendar,
  MapPin,
  Video,
  Users,
  Lightning,
  Plus,
  ArrowRight,
  Clock,
  Ticket,
  CreditCard,
  Globe,
  Bank,
  QrCode,
  Building
} from '@phosphor-icons/react';

const EventCreatePage = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [qrCodeUploading, setQrCodeUploading] = useState(false);
  const [qrCodePreview, setQrCodePreview] = useState(null);
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    event_type: 'sector_collision',
    format: 'virtual',
    sector_requirements: [],
    metric_focus: 'economic',
    max_attendees: 100,
    location_name: '',
    virtual_room_url: '',
    starts_at: '',
    ends_at: '',
    is_invitation_only: false,
    // Schedule
    agenda: [],
    sessions: [],
    activities: [],
    timings: [],
    schedule_published: false,
    // Payment settings
    payment_provider: null,
    stripe_account_id: null,
    paypal_email: null,
    custom_payment_url: null,
    custom_payment_instructions: null,
    payout_schedule: 'daily',
    platform_fee_percent: 0,
    // Bank Transfer
    bank_name: '',
    bank_account_number: '',
    bank_routing_number: '',
    bank_account_name: '',
    bank_instructions: '',
    // Bank QR Code
    bank_qr_code_url: ''
  });

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const toggleSector = (sector) => {
    const sectors = formData.sector_requirements.includes(sector)
      ? formData.sector_requirements.filter(s => s !== sector)
      : [...formData.sector_requirements, sector];
    handleChange('sector_requirements', sectors);
  };

  const handleQRCodeFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
    if (!allowedTypes.includes(file.type)) {
      toast.error('Please upload a valid image file (PNG, JPG, GIF)');
      return;
    }

    // Validate file size (10MB max)
    if (file.size > 10 * 1024 * 1024) {
      toast.error(t('toast.image_size_must_be_less_than_10mb'));
      return;
    }

    setQrCodeUploading(true);
    try {
      // Create preview URL
      const previewUrl = URL.createObjectURL(file);
      setQrCodePreview(previewUrl);

      // Upload to server
      const response = await eventsAPI.uploadImage('temp-qr', file, 'qr_code');
      const uploadedUrl = response.data?.image_url || response.data?.url;
      if (uploadedUrl) {
        handleChange('bank_qr_code_url', uploadedUrl);
        toast.success(t('events.qrCodeUploaded'));
      }
    } catch (error) {
      console.error('QR code upload error:', error);
      // If upload fails, still allow using the file as preview
      toast.error(t('events.qrCodeUploadFailed'));
    } finally {
      setQrCodeUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.title || !formData.description || !formData.starts_at || !formData.ends_at) {
      toast.error(t('toast.please_fill_in_all_required_fields'));
      return;
    }

    if (new Date(formData.ends_at) <= new Date(formData.starts_at)) {
      toast.error(t('toast.end_time_must_be_after_start_time'));
      return;
    }

    setLoading(true);
    try {
      const response = await eventsAPI.create(formData);
      toast.success(t('toast.event_created_successfully'));
      navigate(`/events/${response.data.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || t('toast.failed_to_create_event'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[var(--gcn-bg-base)]" data-testid="event-create-page">
      <Navigation />
      
      <main className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
        {/* Back Button */}
        <button 
          onClick={() => navigate('/events')}
          className="flex items-center gap-2 text-slate-600 hover:text-slate-900 mb-6"
        >
          <ArrowLeft size={18} />
          <span className="text-sm">Back to Events</span>
        </button>

        <div className="gcn-card">
          {/* Header */}
          <div className="p-6 border-b border-slate-100">
            <h1 className="text-2xl font-serif font-bold text-slate-900 flex items-center gap-3">
              <Calendar size={28} weight="duotone" className="text-[var(--gcn-brand-primary)]" />
              {t('organizeEventTitle')}
            </h1>
            <p className="text-slate-600 mt-1">{t('createGathering')}</p>

            {/* Progress Steps */}
            <div className="flex items-center gap-4 mt-6">
              <div className={`flex items-center gap-2 ${step >= 1 ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center font-mono font-bold ${
                  step >= 1 ? 'bg-[var(--gcn-brand-primary)] text-white' : 'bg-slate-200'
                }`}>1</div>
                <span className="text-sm font-medium">{t('stepDetails')}</span>
              </div>
              <div className="flex-1 h-0.5 bg-slate-200" />
              <div className={`flex items-center gap-2 ${step >= 2 ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center font-mono font-bold ${
                  step >= 2 ? 'bg-[var(--gcn-brand-primary)] text-white' : 'bg-slate-200'
                }`}>2</div>
                <span className="text-sm font-medium">{t('stepSchedule')}</span>
              </div>
              <div className="flex-1 h-0.5 bg-slate-200" />
              <div className={`flex items-center gap-2 ${step >= 3 ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center font-mono font-bold ${
                  step >= 3 ? 'bg-[var(--gcn-brand-primary)] text-white' : 'bg-slate-200'
                }`}>3</div>
                <span className="text-sm font-medium">{t('stepPayment')}</span>
              </div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="p-6">
            {step === 1 && (
              <div className="space-y-6">
                {/* Event Type */}
                <div>
                  <Label>{t('forms.eventType')} *</Label>
                  <div className="grid grid-cols-3 gap-3 mt-2">
                    {[
                      { value: 'flash_strategy', label: t('events.flashStrategy'), icon: Lightning, desc: t('events.urgentResponse') },
                      { value: 'sector_collision', label: t('events.sectorCollision'), icon: Users, desc: t('events.crossSector') },
                      { value: 'grand_council', label: t('events.grandCouncil'), icon: Calendar, desc: t('events.allSectorSummit') }
                    ].map(({ value, label, icon: Icon, desc }) => (
                      <button
                        key={value}
                        type="button"
                        onClick={() => handleChange('event_type', value)}
                        className={`p-4 rounded-lg border-2 transition-all text-left ${
                          formData.event_type === value
                            ? 'border-[var(--gcn-brand-primary)] bg-blue-50'
                            : 'border-slate-200 hover:border-slate-300'
                        }`}
                        data-testid={`event-type-${value}`}
                      >
                        <Icon size={24} weight={formData.event_type === value ? 'fill' : 'regular'} 
                          className={formData.event_type === value ? 'text-[var(--gcn-brand-primary)]' : 'text-slate-400'} />
                        <p className="font-medium mt-2">{label}</p>
                        <p className="text-xs text-slate-500">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Title */}
                <div>
                  <Label htmlFor="title">{t('forms.eventTitle')} *</Label>
                  <Input
                    id="title"
                    placeholder={t('events.titlePlaceholder')}
                    className="mt-1.5"
                    value={formData.title}
                    onChange={(e) => handleChange('title', e.target.value)}
                    required
                    data-testid="event-title-input"
                  />
                </div>

                {/* Description */}
                <div>
                  <Label htmlFor="description">{t('forms.description')} *</Label>
                  <Textarea
                    id="description"
                placeholder={t('events.descPlaceholder')}
                    className="mt-1.5 min-h-[150px]"
                    value={formData.description}
                    onChange={(e) => handleChange('description', e.target.value)}
                    required
                    data-testid="event-description-input"
                  />
                </div>

                {/* Format */}
                <div>
                  <Label>{t('forms.eventFormat')} *</Label>
                  <div className="flex gap-3 mt-2">
                    {[
                      { value: 'virtual', icon: Video, label: t('events.virtual') },
                      { value: 'physical', icon: MapPin, label: t('events.physical') },
                      { value: 'hybrid', icon: Users, label: t('events.hybrid') }
                    ].map(({ value, icon: Icon, label }) => (
                      <button
                        key={value}
                        type="button"
                        onClick={() => handleChange('format', value)}
                        className={`flex-1 p-3 rounded-lg border-2 flex items-center justify-center gap-2 ${
                          formData.format === value
                            ? 'border-[var(--gcn-brand-primary)] bg-blue-50 text-[var(--gcn-brand-primary)]'
                            : 'border-slate-200 text-slate-600 hover:border-slate-300'
                        }`}
                        data-testid={`format-${value}`}
                      >
                        <Icon size={18} />
                        <span className="font-medium">{label}</span>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Sector Requirements */}
                <div>
                  <Label>{t('forms.openToSectors')}</Label>
                  <p className="text-xs text-slate-500 mb-2">{t('events.leaveEmptyForAll')}</p>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(SECTORS).map(([key, info]) => (
                      <button
                        key={key}
                        type="button"
                        onClick={() => toggleSector(key)}
                        className={`sector-badge sector-${key} cursor-pointer transition-opacity ${
                          formData.sector_requirements.includes(key) || formData.sector_requirements.length === 0
                            ? 'opacity-100'
                            : 'opacity-40'
                        }`}
                        data-testid={`sector-req-${key}`}
                      >
                        {t(`sectors.${key}.shortName`, { defaultValue: info.shortName })}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Metric Focus */}
                <div>
                  <Label>{t('forms.focusArea')} *</Label>
                  <Select 
                    value={formData.metric_focus} 
                    onValueChange={(v) => handleChange('metric_focus', v)}
                  >
                    <SelectTrigger className="mt-1.5" data-testid="metric-focus-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {METRICS.map((m) => (
                        <SelectItem key={m} value={m} className="capitalize">{m}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="flex justify-end pt-4">
                  <Button 
                    type="button" 
                    className="btn-primary"
                    onClick={() => setStep(2)}
                    data-testid="next-step-btn"
                  >
                    {t('common.continue')}
                    <ArrowRight size={18} className="ml-1.5" />
                  </Button>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-6">
                {/* Back to Step 1 */}
                <button 
                  type="button"
                  onClick={() => setStep(1)}
                  className="flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900"
                >
                  <ArrowLeft size={14} />
                  {t('common.back')}
                </button>

                {/* Date & Time */}
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="starts_at">{t('forms.startDateTime')} *</Label>
                    <Input
                      id="starts_at"
                      type="datetime-local"
                      className="mt-1.5"
                      value={formData.starts_at}
                      onChange={(e) => handleChange('starts_at', e.target.value)}
                      required
                      data-testid="event-starts-at"
                    />
                  </div>
                  <div>
                    <Label htmlFor="ends_at">{t('forms.endDateTime')} *</Label>
                    <Input
                      id="ends_at"
                      type="datetime-local"
                      className="mt-1.5"
                      value={formData.ends_at}
                      onChange={(e) => handleChange('ends_at', e.target.value)}
                      required
                      data-testid="event-ends-at"
                    />
                  </div>
                </div>

                {/* Location */}
                {(formData.format === 'physical' || formData.format === 'hybrid') && (
                  <div>
                    <Label htmlFor="location_name">{t('forms.venueLocation')}</Label>
                    <div className="mt-1.5 relative">
                      <MapPin size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                      <Input
                        id="location_name"
                        placeholder={t('events.locationPlaceholder')}
                        className="pl-10"
                        value={formData.location_name}
                        onChange={(e) => handleChange('location_name', e.target.value)}
                        data-testid="event-location"
                      />
                    </div>
                  </div>
                )}

                {/* Virtual Room */}
                {(formData.format === 'virtual' || formData.format === 'hybrid') && (
                  <div>
                    <Label htmlFor="virtual_room_url">{t('forms.virtualRoomUrl')}</Label>
                    <div className="mt-1.5 relative">
                      <Video size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                      <Input
                        id="virtual_room_url"
                        placeholder={t('events.virtualLinkPlaceholder')}
                        className="pl-10"
                        value={formData.virtual_room_url}
                        onChange={(e) => handleChange('virtual_room_url', e.target.value)}
                        data-testid="event-virtual-url"
                      />
                    </div>
                  </div>
                )}

                {/* Max Attendees */}
                <div>
                  <Label htmlFor="max_attendees">{t('forms.maxAttendees')}</Label>
                  <div className="mt-1.5 relative">
                    <Users size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <Input
                      id="max_attendees"
                      type="number"
                      min="1"
                      max="10000"
                      className="pl-10"
                      value={formData.max_attendees}
                      onChange={(e) => handleChange('max_attendees', parseInt(e.target.value) || 100)}
                      data-testid="event-max-attendees"
                    />
                  </div>
                </div>

                {/* Invitation Only */}
                <div className="flex items-center gap-3 p-4 bg-slate-50 rounded-lg">
                  <input
                    type="checkbox"
                    id="is_invitation_only"
                    checked={formData.is_invitation_only}
                    onChange={(e) => handleChange('is_invitation_only', e.target.checked)}
                    className="w-5 h-5 rounded border-slate-300"
                    data-testid="event-invitation-only"
                  />
                  <div>
                    <Label htmlFor="is_invitation_only" className="cursor-pointer">{t('events.invitationOnly')}</Label>
                    <p className="text-xs text-slate-500">Only invited members can attend</p>
                  </div>
                </div>

                {/* Schedule - Simple Agenda */}
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="agenda">{t("events.agenda") || "Agenda"}</Label>
                    <p className="text-xs text-slate-500 mb-2">Add key agenda items (one per line)</p>
                    <Textarea
                      id="agenda"
                      value={formData.agenda?.join("\n") || ""}
                      onChange={(e) => handleChange("agenda", e.target.value.split("\n").filter(Boolean))}
                      placeholder="Welcome and introduction\nKeynote speech\nNetworking session"
                      rows={4}
                      className="mt-1.5"
                      data-testid="event-agenda"
                    />
                  </div>
                </div>

                {/* Submit */}
                <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
                  <Button 
                    type="button" 
                    variant="outline"
                    onClick={() => setStep(3)}
                  >
                    {t('common.continue')}
                    <ArrowRight size={18} className="ml-1.5" />
                  </Button>
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-6">
                {/* Back to Step 2 */}
                <button 
                  type="button"
                  onClick={() => setStep(2)}
                  className="flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900"
                >
                  <ArrowLeft size={14} />
                  {t('common.back')}
                </button>

                {/* Payment Provider Selection */}
                <div>
                  <Label>{t('events.paymentProvider') || 'Payment Provider'}</Label>
                  <p className="text-xs text-slate-500 mb-2">Select how you want to accept payments</p>
                  <div className="grid grid-cols-3 gap-3 mt-2">
                    {[
                      { value: null, label: t('events.free') || 'Free', icon: Users, desc: 'No payment required' },
                      { value: 'stripe', label: 'Stripe', icon: CreditCard, desc: 'Credit/debit cards' },
                      { value: 'paypal', label: 'PayPal', icon: Bank, desc: 'PayPal payments' },
                      { value: 'bank_transfer', label: t('events.bankTransfer') || 'Bank Transfer', icon: Building, desc: 'Wire transfer' },
                      { value: 'bank_qr', label: t('events.bankQR') || 'Bank QR', icon: QrCode, desc: 'QR code payment' }
                    ].map(({ value, label, icon: Icon, desc }) => (
                      <button
                        key={value || 'free'}
                        type="button"
                        onClick={() => handleChange('payment_provider', value)}
                        className={`p-4 rounded-lg border-2 transition-all text-center ${
                          formData.payment_provider === value
                            ? 'border-[var(--gcn-brand-primary)] bg-blue-50'
                            : 'border-slate-200 hover:border-slate-300'
                        }`}
                      >
                        <Icon size={24} weight={formData.payment_provider === value ? 'fill' : 'regular'} 
                          className={formData.payment_provider === value ? 'text-[var(--gcn-brand-primary)] mx-auto' : 'text-slate-400 mx-auto'} />
                        <p className="font-medium mt-2">{label}</p>
                        <p className="text-xs text-slate-500">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Stripe Configuration */}
                {formData.payment_provider === 'stripe' && (
                  <div className="p-4 bg-blue-50 rounded-lg space-y-4">
                    <div className="flex items-center gap-2 text-blue-700">
                      <CreditCard size={20} />
                      <span className="font-medium">Stripe Connect</span>
                    </div>
                    <p className="text-sm text-blue-600">
                      Connect your Stripe account to accept credit and debit card payments.
                      You'll receive payouts directly to your bank account.
                    </p>
                    <div>
                      <Label htmlFor="stripe_account_id">{t('events.stripeAccountId') || 'Stripe Account ID'}</Label>
                      <Input
                        id="stripe_account_id"
                        placeholder="acct_..."
                        className="mt-1.5"
                        value={formData.stripe_account_id || ''}
                        onChange={(e) => handleChange('stripe_account_id', e.target.value)}
                      />
                    </div>
                  </div>
                )}

                {/* PayPal Configuration */}
                {formData.payment_provider === 'paypal' && (
                  <div className="p-4 bg-blue-50 rounded-lg space-y-4">
                    <div className="flex items-center gap-2 text-blue-700">
                      <Bank size={20} />
                      <span className="font-medium">PayPal</span>
                    </div>
                    <p className="text-sm text-blue-600">
                      Enter your PayPal email to receive payments.
                    </p>
                    <div>
                      <Label htmlFor="paypal_email">{t('events.paypalEmail') || 'PayPal Email'}</Label>
                      <Input
                        id="paypal_email"
                        type="email"
                        placeholder="you@example.com"
                        className="mt-1.5"
                        value={formData.paypal_email || ''}
                        onChange={(e) => handleChange('paypal_email', e.target.value)}
                      />
                    </div>
                  </div>
                )}

                {/* Bank Transfer Configuration */}
                {formData.payment_provider === 'bank_transfer' && (
                  <div className="p-4 bg-blue-50 rounded-lg space-y-4">
                    <div className="flex items-center gap-2 text-blue-700">
                      <Building size={20} />
                      <span className="font-medium">{t('events.bankTransfer') || 'Bank Transfer'}</span>
                    </div>
                    <p className="text-sm text-blue-600">
                      Provide bank details for wire transfers.
                    </p>
                    <div className="grid md:grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="bank_name">{t('events.bankName') || 'Bank Name'}</Label>
                        <Input
                          id="bank_name"
                          placeholder="e.g., Chase Bank"
                          className="mt-1.5"
                          value={formData.bank_name || ''}
                          onChange={(e) => handleChange('bank_name', e.target.value)}
                        />
                      </div>
                      <div>
                        <Label htmlFor="bank_account_name">{t('events.bankAccountName') || 'Account Holder Name'}</Label>
                        <Input
                          id="bank_account_name"
                          placeholder="Full account name"
                          className="mt-1.5"
                          value={formData.bank_account_name || ''}
                          onChange={(e) => handleChange('bank_account_name', e.target.value)}
                        />
                      </div>
                      <div>
                        <Label htmlFor="bank_account_number">{t('events.bankAccountNumber') || 'Account Number'}</Label>
                        <Input
                          id="bank_account_number"
                          placeholder="Account number"
                          className="mt-1.5"
                          value={formData.bank_account_number || ''}
                          onChange={(e) => handleChange('bank_account_number', e.target.value)}
                        />
                      </div>
                      <div>
                        <Label htmlFor="bank_routing_number">{t('events.bankRoutingNumber') || 'Routing/SWIFT Code'}</Label>
                        <Input
                          id="bank_routing_number"
                          placeholder="SWIFT or routing number"
                          className="mt-1.5"
                          value={formData.bank_routing_number || ''}
                          onChange={(e) => handleChange('bank_routing_number', e.target.value)}
                        />
                      </div>
                    </div>
                    <div>
                      <Label htmlFor="bank_instructions">{t('events.bankInstructions') || 'Additional Instructions'}</Label>
                      <Textarea
                        id="bank_instructions"
                        placeholder="Any special instructions for the transfer..."
                        className="mt-1.5"
                        value={formData.bank_instructions || ''}
                        onChange={(e) => handleChange('bank_instructions', e.target.value)}
                      />
                    </div>
                  </div>
                )}

                {/* Bank QR Code Configuration */}
                {formData.payment_provider === 'bank_qr' && (
                  <div className="p-4 bg-blue-50 rounded-lg space-y-4">
                    <div className="flex items-center gap-2 text-blue-700">
                      <QrCode size={20} />
                      <span className="font-medium">{t('events.bankQR') || 'Bank QR Code'}</span>
                    </div>
                    <p className="text-sm text-blue-600">
                      Upload a QR code image or provide a URL to your bank's payment QR code.
                    </p>
                    
                    {/* Option 1: Upload QR Code Image */}
                    <div>
                      <Label>{t('events.uploadBankQR') || 'Upload QR Code Image'}</Label>
                      <div className="mt-1.5">
                        <label className="cursor-pointer">
                          <input
                            type="file"
                            accept="image/*"
                            onChange={(e) => handleQRCodeFileSelect(e)}
                            className="hidden"
                            data-testid="bank-qr-upload-input"
                          />
                          <div className={`border-2 border-dashed rounded-lg p-4 text-center transition-colors ${
                            qrCodeUploading ? 'bg-slate-100 cursor-wait' : 'border-slate-300 hover:border-blue-400'
                          }`}>
                            {qrCodeUploading ? (
                              <div className="flex items-center justify-center gap-2 text-slate-500">
                                <div className="animate-spin w-5 h-5 border-2 border-slate-300 border-t-blue-500 rounded-full" />
                                <span>{t('common.uploading')}</span>
                              </div>
                            ) : qrCodePreview ? (
                              <div className="relative inline-block">
                                <img src={qrCodePreview} alt="QR Code Preview" className="max-h-32 mx-auto rounded" />
                                <p className="text-xs text-green-600 mt-2">{t('events.qrCodeUploaded')}</p>
                              </div>
                            ) : (
                              <div className="text-slate-500">
                                <QrCode size={32} className="mx-auto mb-2 text-slate-400" />
                                <p className="text-sm">{t('events.clickToUploadQR')}</p>
                                <p className="text-xs text-slate-400 mt-1">PNG, JPG up to 10MB</p>
                              </div>
                            )}
                          </div>
                        </label>
                      </div>
                    </div>

                    {/* Option 2: Or enter URL */}
                    <div className="relative">
                      <div className="absolute inset-0 flex items-center">
                        <div className="w-full border-t border-slate-200" />
                      </div>
                      <div className="relative flex justify-center text-sm">
                        <span className="px-2 bg-blue-50 text-slate-500">{t('common.or')}</span>
                      </div>
                    </div>

                    <div>
                      <Label htmlFor="bank_qr_code_url">{t('events.bankQRUrl') || 'Or enter QR Code Image URL'}</Label>
                      <Input
                        id="bank_qr_code_url"
                        placeholder="https://example.com/qr-code.png"
                        className="mt-1.5"
                        value={formData.bank_qr_code_url || ''}
                        onChange={(e) => handleChange('bank_qr_code_url', e.target.value)}
                      />
                      <p className="text-xs text-slate-500 mt-1">
                        {t('events.enterQRUrlHint')}
                      </p>
                    </div>
                  </div>
                )}

                {/* Platform Fee */}
                {formData.payment_provider && (
                  <div>
                    <Label htmlFor="platform_fee_percent">{t('events.platformFee') || 'Platform Fee (%)'}</Label>
                    <p className="text-xs text-slate-500 mb-2">Optional fee to support the platform (0 = free)</p>
                    <Input
                      id="platform_fee_percent"
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      className="mt-1.5"
                      value={formData.platform_fee_percent}
                      onChange={(e) => handleChange('platform_fee_percent', parseFloat(e.target.value) || 0)}
                    />
                  </div>
                )}

                {/* Payout Schedule */}
                {formData.payment_provider && (
                  <div>
                    <Label>{t('events.payoutSchedule') || 'Payout Schedule'}</Label>
                    <Select 
                      value={formData.payout_schedule} 
                      onValueChange={(v) => handleChange('payout_schedule', v)}
                    >
                      <SelectTrigger className="mt-1.5">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="daily">{t('events.daily') || 'Daily'}</SelectItem>
                        <SelectItem value="weekly">{t('events.weekly') || 'Weekly'}</SelectItem>
                        <SelectItem value="monthly">{t('events.monthly') || 'Monthly'}</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                )}

                {/* Submit */}
                <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
                  <Button 
                    type="button" 
                    variant="outline"
                    onClick={() => navigate('/events')}
                  >
                    <X size={18} className="mr-2" />
                    Cancel
                  </Button>
                  <Button 
                    type="submit" 
                    className="btn-gold"
                    disabled={loading}
                    data-testid="create-event-submit"
                  >
                    {loading ? 'Creating...' : 'Create Event'}
                    {!loading && <Calendar size={18} className="ml-1.5" />}
                  </Button>
                </div>
              </div>
            )}
          </form>
        </div>
      </main>
    </div>
  );
};

export default EventCreatePage;
