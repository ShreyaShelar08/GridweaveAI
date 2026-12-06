import {
  Activity, BrainCircuit, FileText, LayoutDashboard, Plus, ShieldCheck, Store, Sun, Tag, Upload, Users, Wallet,
} from 'lucide-react';

import SellerOverview from './pages/seller/SellerOverview';
import MyPlants from './pages/seller/MyPlants';
import RegisterPlant from './pages/seller/RegisterPlant';
import ListingsPricing from './pages/seller/ListingsPricing';
import PushReadings from './pages/seller/PushReadings';

import BuyerOverview from './pages/buyer/BuyerOverview';
import BuyerProfile from './pages/buyer/BuyerProfile';
import Marketplace from './pages/buyer/Marketplace';
import Recommendations from './pages/buyer/Recommendations';
import Payment from './pages/buyer/Payment';

import AdminOverview from './pages/admin/AdminOverview';
import UserManagement from './pages/admin/UserManagement';
import AdminPlants from './pages/admin/AdminPlants';
import BillingReports from './pages/admin/BillingReports';
import AuditLog from './pages/admin/AuditLog';

import Contracts from './pages/shared/Contracts';
import Invoices from './pages/shared/Invoices';

// The single source of truth for the sidebar AND the URLs.  URL = /<role>/<path>
export const NAV = {
  seller: [
    { path: '', label: 'Overview', title: 'Seller Dashboard', icon: LayoutDashboard, element: <SellerOverview /> },
    { path: 'plants', label: 'My Plants', icon: Sun, element: <MyPlants /> },
    { path: 'register-plant', label: 'Register Plant', icon: Plus, element: <RegisterPlant /> },
    { path: 'pricing', label: 'Listings & Pricing', icon: Tag, element: <ListingsPricing /> },
    { path: 'readings', label: 'Push Readings', icon: Upload, element: <PushReadings /> },
    { path: 'contracts', label: 'My Contracts', icon: FileText, element: <Contracts /> },
    { path: 'earnings', label: 'Earnings & Invoices', icon: Wallet, element: <Invoices /> },
  ],
  buyer: [
    { path: '', label: 'Overview', title: 'Buyer Dashboard', icon: LayoutDashboard, element: <BuyerOverview /> },
    { path: 'profile', label: 'Consumption Profile', icon: Activity, element: <BuyerProfile /> },
    { path: 'marketplace', label: 'Marketplace', icon: Store, element: <Marketplace /> },
    { path: 'recommendations', label: 'AI Recommendations', icon: BrainCircuit, element: <Recommendations /> },
    { path: 'contracts', label: 'My Contracts', icon: FileText, element: <Contracts /> },
    { path: 'invoices', label: 'Invoices', icon: Wallet, element: <Invoices /> },
    { path: 'payment', label: 'Payment', icon: ShieldCheck, element: <Payment /> },
  ],
  admin: [
    { path: '', label: 'Overview', title: 'Admin Overview', icon: LayoutDashboard, element: <AdminOverview /> },
    { path: 'users', label: 'User Management', icon: Users, element: <UserManagement /> },
    { path: 'plants', label: 'Listed Plants', icon: Sun, element: <AdminPlants /> },
    { path: 'contracts', label: 'Contract Monitoring', icon: FileText, element: <Contracts /> },
    { path: 'billing', label: 'Billing & Reports', icon: Wallet, element: <BillingReports /> },
    { path: 'audit', label: 'Audit Log & Health', icon: Activity, element: <AuditLog /> },
  ],
};
