import { createContext, useContext } from 'react';

// Tells any page which role it is currently shown for ('seller' | 'buyer' | 'admin').
export const RoleContext = createContext('seller');
export const useRole = () => useContext(RoleContext);
